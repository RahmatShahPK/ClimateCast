"""Optional browser smoke test; requires playwright and Chromium installed."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
server=subprocess.Popen([sys.executable,"-m","http.server","8765","--bind","127.0.0.1"],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    time.sleep(.8)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"),args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto("http://127.0.0.1:8765",wait_until="networkidle")
        assert page.locator("#source").inner_text().startswith("Illustrative")
        assert page.locator("#daily .day").count()==7
        assert page.locator("#hour-table tr").count()==24
        page.screenshot(path=str(root/"docs"/"dashboard.png"),full_page=True)
        page.locator("#chart-rain").click()
        assert page.locator("#chart-rain").get_attribute("aria-pressed")=="true"
        page.locator("#day-select").select_option(index=2)
        assert page.locator("#hour-table tr").count()==24
        page.locator("#favorite").click()
        assert page.locator("#saved-list button").count()==1
        page.locator("#favorite").click()
        assert page.locator("#saved-list button").count()==0
        page.locator("#fahrenheit").click()
        assert page.locator("#temperature").inner_text().endswith("°F")
        page.locator("#celsius").click()
        with page.expect_download() as dl:
            page.locator("#export").click()
        assert "DEMO" in dl.value.suggested_filename
        page.locator('button[data-view="lab"]').click()
        page.wait_for_function("document.querySelector('#mae').textContent !== '–'")
        assert page.locator("#model-table tr").count()==96
        page.locator('[data-horizon="24"]').click()
        assert page.locator("#prediction-description").inner_text().startswith("24-hour")
        page.locator("#algorithm").select_option("boosting")
        assert "Gradient boosting" in page.locator("#prediction-description").inner_text()
        page.screenshot(path=str(root/"docs"/"model-lab.png"),full_page=True)
        page.locator('button[data-view="forecast"]').click()
        # Mock provider response to verify the UI integration without calling external servers.
        fixture=page.evaluate("async () => {const m=await import('./weather.js');return m.demoWeather(m.cities.Rome)}")
        page.route("https://api.open-meteo.com/**",lambda route:route.fulfill(json=fixture,headers={"access-control-allow-origin":"*"}))
        page.route("https://geocoding-api.open-meteo.com/**",lambda route:route.fulfill(json={"results":[{"name":"Rome","country":"Italy","latitude":41.9,"longitude":12.5}]},headers={"access-control-allow-origin":"*"}))
        page.locator("#search").fill("Rome")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#results button").click()
        page.wait_for_function("document.querySelector('#source').textContent.startsWith('Live provider')")
        assert page.locator("#location").inner_text()=="Rome, Italy"
        page.unroute("https://api.open-meteo.com/**")
        page.route("https://api.open-meteo.com/**",lambda route:route.abort())
        page.locator("#refresh").click()
        page.wait_for_function("document.querySelector('#status').textContent.includes('Live data unavailable')")
        assert page.locator("#source").inner_text().startswith("Illustrative")
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path=str(root/"docs"/"mobile.png"),full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert not errors,errors
        browser.close()
        print("Browser smoke test passed: demo, units, CSV, model lab, mocked search/forecast, failure fallback and mobile layout.")
finally:
    server.terminate();server.wait(timeout=5)
