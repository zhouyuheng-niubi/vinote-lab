import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

async def main():
    print("Starting Bilibili Login Browser...")
    async with async_playwright() as p:
        # Launch headful so user can see it or we can pass captcha if needed
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        print("Navigating to Bilibili login...")
        await page.goto("https://passport.bilibili.com/login")
        
        # Click login by password
        try:
            await page.wait_for_selector('.login-sms-pwd', timeout=5000)
            await page.click('.login-sms-pwd')
        except:
            pass # Maybe already on password page

        print("Entering credentials...")
        # Fill username
        await page.fill('input[placeholder="请输入账号"]', "10000000000")
        # Fill password
        await page.fill('input[placeholder="请输入密码"]', "10000000000ZYH")
        
        # Click login
        await page.click('.btn_primary')
        print("Clicked login! Waiting for success or manual captcha solve...")
        
        # Wait up to 60s for the DedeUserID cookie to appear
        for _ in range(60):
            cookies = await context.cookies()
            if any(c['name'] == 'DedeUserID' for c in cookies):
                print("Login successful! Captcha passed or not required.")
                break
            await asyncio.sleep(1)
        else:
            print("Login failed or timed out. (Maybe captcha was not solved)")
            await browser.close()
            return

        cookies = await context.cookies()
        cookie_dict = {c['name']: c['value'] for c in cookies}
        
        cookie_path = Path(__file__).parent / "bilibili_cookies.txt"
        with open(cookie_path, 'w') as f:
            json.dump(cookie_dict, f)
            
        print(f"Saved {len(cookie_dict)} cookies to {cookie_path}")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
