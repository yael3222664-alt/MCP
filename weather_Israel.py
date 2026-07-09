from mcp.server.fastmcp import FastMCP
from playwright.async_api import TimeoutError as PlaywrightTimeout
from playwright.async_api import async_playwright, Browser, Page


mcp = FastMCP("weather-Israel")

FORECAST_URL = "https://www.weather2day.co.il/forecast"

browser: Browser | None = None
page: Page | None = None


@mcp.tool()
async def open_weather_forecast_israel() -> str:
    """Opens a Chromium browser and navigates to the Israeli weather forecast website.
    
    Returns:
        A message indicating success or failure
    """
    global browser, page
    
    try:
        playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(FORECAST_URL, wait_until="domcontentloaded")
        return f"Successfully opened weather forecast page: {FORECAST_URL}"
    except Exception as e:
        return f"Error opening weather forecast page: {str(e)}"


@mcp.tool()
async def enter_weather_forecast_city_israel(city: str) -> str:
    """Enters a city name into the search input field on the weather forecast page.
    
    Args:
        city: The name of the city to search for
        
    Returns:
        A message indicating success or failure
    """
    global page
    
    if page is None:
        return "Error: Browser page not initialized. Please call open_weather_forecast_israel first."
    
    try:
        await page.click('#city_search_forecast')
        await page.fill('#city_search_forecast', '')
        await page.keyboard.type(city, delay=100)
        await page.wait_for_timeout(1500)
        return f"Successfully entered city: {city}"
    except Exception as e:
        return f"Error entering city name: {str(e)}"


@mcp.tool()
async def select_weather_forecast_city_israel() -> str:
    """Clicks/selects the first item in the dropdown list of cities.
    
    Returns:
        A message indicating success or failure
    """
    global page
    
    if page is None:
        return "Error: Browser page not initialized. Please call open_weather_forecast_israel first."
    
    try:
        await page.click('#city_search_forecastautocomplete-list div:first-child')
        await page.wait_for_timeout(2000)
        return "Successfully selected first city from dropdown"
    except Exception as e:
        return f"Error selecting city from dropdown: {str(e)}"


@mcp.tool()
async def get_weather_page_content() -> str:
    """Extracts the weather forecast data from the currently loaded page.
    
    Returns:
        The weather forecast text content from the page, or an error message
    """
    global page
    
    if page is None:
        return "Error: Browser page not initialized. Please call open_weather_forecast_israel first."
    
    try:
        await page.wait_for_timeout(2000)
        
        content = await page.evaluate("""
            () => {
                const mainContent = document.querySelector('body');
                return mainContent ? mainContent.innerText : '';
            }
        """)
        
        if not content or len(content.strip()) == 0:
            return "Error: No content found on the page"
        
        cleaned_content = '\n'.join(line.strip() for line in content.split('\n') if line.strip())
        
        return cleaned_content
    except Exception as e:
        return f"Error extracting weather content: {str(e)}"


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
