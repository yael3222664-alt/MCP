import asyncio
from contextlib import AsyncExitStack
from typing import Any
import os
import json

import httpx
from client import MCPClient
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY or API_KEY not found in environment variables. Please set one in your .env file")

GEMINI_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"


def call_gemini(contents: list, tools: list | None = None) -> dict:
    """Call Gemini REST API directly with SSL verification disabled for Netfree"""
    body: dict[str, Any] = {"contents": contents}
    if tools:
        body["tools"] = tools
    
    with httpx.Client(verify=False, timeout=60.0) as client:
        response = client.post(GEMINI_API_URL, json=body)
        response.raise_for_status()
        return response.json()


class ChatHost:
    def __init__(self):
        self.mcp_clients: list[MCPClient] = [
            MCPClient("./weather_USA.py"),
            MCPClient("./weather_Israel.py")
        ]
        self.tool_clients: dict[str, tuple[MCPClient, str]] = {}
        self.clients_connected = False
        self.exit_stack = AsyncExitStack()

    async def connect_mcp_clients(self):
        """Connect all configured MCP clients once."""
        if self.clients_connected:
            return

        for client in self.mcp_clients:
            if client.session is None:
                await client.connect_to_server()

        if not self.mcp_clients:
            raise RuntimeError("No MCP clients are connected")

        self.clients_connected = True

    async def get_available_tools(self) -> list[dict[str, Any]]:
        """Collect tools from all MCP clients and map them back to their owner."""
        await self.connect_mcp_clients()
        self.tool_clients = {}
        available_tools: list[dict[str, Any]] = []

        for client in self.mcp_clients:
            if client.session is None:
                print(f"Warning: MCP client {client.client_name} is not connected, skipping")
                continue

            try:
                response = await client.session.list_tools()
                for tool in response.tools:
                    exposed_name = f"{client.client_name}__{tool.name}"
                    if exposed_name in self.tool_clients:
                        raise RuntimeError(f"Duplicate tool name detected: {exposed_name}")

                    self.tool_clients[exposed_name] = (client, tool.name)
                    available_tools.append(
                        {
                            "name": exposed_name,
                            "description": f"[{client.client_name}] {tool.description}",
                            "input_schema": tool.inputSchema,
                        }
                    )
            except Exception as e:
                print(f"Warning: Failed to get tools from {client.client_name}: {str(e)}")
                continue

        if not available_tools:
            raise RuntimeError("No tools available from any MCP client")

        return available_tools


    def build_gemini_tools(self, available_tools: list[dict[str, Any]]) -> list[dict]:
        """Build Gemini tool declarations for the REST API"""
        declarations = []
        for tool in available_tools:
            schema = tool["input_schema"]
            parameters = {"type": "OBJECT", "properties": {}}
            
            if isinstance(schema, dict) and "properties" in schema:
                for prop_name, prop_def in schema["properties"].items():
                    if isinstance(prop_def, dict):
                        prop_type = prop_def.get("type", "string").upper()
                        prop_entry = {"type": prop_type}
                        if "description" in prop_def:
                            prop_entry["description"] = prop_def["description"]
                        parameters["properties"][prop_name] = prop_entry
                    else:
                        parameters["properties"][prop_name] = {"type": "STRING"}
                
                if "required" in schema and schema["required"]:
                    parameters["required"] = schema["required"]
            
            decl = {
                "name": tool["name"],
                "description": tool["description"],
            }
            if parameters["properties"]:
                decl["parameters"] = parameters
            
            declarations.append(decl)
        
        return [{"functionDeclarations": declarations}]
    
    async def process_query(self, query: str) -> str:
        """Process a query using Gemini and available tools"""
        available_tools = await self.get_available_tools()
        gemini_tools = self.build_gemini_tools(available_tools)
        
        contents = [{"role": "user", "parts": [{"text": query}]}]
        final_text = []
        
        max_iterations = 10
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            response_data = call_gemini(contents, gemini_tools)
            
            if "candidates" not in response_data or not response_data["candidates"]:
                break
            
            candidate = response_data["candidates"][0]
            if "content" not in candidate or "parts" not in candidate["content"]:
                break
            
            parts = candidate["content"]["parts"]
            contents.append({"role": "model", "parts": parts})
            
            function_calls = [p for p in parts if "functionCall" in p]
            
            if not function_calls:
                for p in parts:
                    if "text" in p:
                        final_text.append(p["text"])
                break
            
            function_response_parts = []
            for p in function_calls:
                fc = p["functionCall"]
                tool_name = fc["name"]
                tool_args = fc.get("args", {})
                
                if tool_name not in self.tool_clients:
                    raise RuntimeError(f"Unknown tool requested by model: {tool_name}")
                
                client, original_tool_name = self.tool_clients[tool_name]
                if client.session is None:
                    raise RuntimeError(f"MCP client {client.client_name} is not connected")
                
                result = await client.session.call_tool(original_tool_name, tool_args)
                final_text.append(f"[Calling tool {tool_name} with args {tool_args}]")
                
                result_content = result.content
                if isinstance(result_content, list):
                    result_text = json.dumps([item.text if hasattr(item, 'text') else str(item) for item in result_content])
                else:
                    result_text = str(result_content)
                
                function_response_parts.append({
                    "functionResponse": {
                        "name": tool_name,
                        "response": {"result": result_text}
                    }
                })
            
            contents.append({"role": "user", "parts": function_response_parts})
        
        return "\n".join(final_text)
    
    async def chat_loop(self):
        """Run an interactive chat loop"""
        print("\nMCP Client Started!")
        print("Type your queries or 'quit' to exit.")
        
        while True:
            try:
                query = input("\nQuery: ").strip()
                
                if query.lower() == 'quit':
                    break
                
                response = await self.process_query(query)
                print("\n" + response)
                
            except Exception as e:
                print(f"\nchat_loop Error: {str(e)}")
                
    async def cleanup(self):
        """Clean up resources"""
        for client in reversed(self.mcp_clients):
            await client.cleanup()
        await self.exit_stack.aclose()
        
        
async def main():
    host = ChatHost()
    try:
        await host.chat_loop()
    finally:
        await host.cleanup()
        
if __name__ == "__main__":
    asyncio.run(main())
