import json
from pathlib import Path
import os

try:
    import browser_cookie3
except ImportError:
    print("Please install browser_cookie3: pip install browser-cookie3")
    exit(1)

def extract_bilibili_cookies():
    print("Attempting to extract Bilibili cookies from local browsers (Chrome, Safari, Edge, Firefox, etc.)...")
    bilibili_cookies = {}
    
    # Try to load cookies for bilibili.com
    # Mac users might get a prompt to enter their password to allow Python access to the Keychain
    try:
        cj = browser_cookie3.load(domain_name='.bilibili.com')
        for cookie in cj:
            bilibili_cookies[cookie.name] = cookie.value
    except Exception as e:
        print(f"Error extracting cookies (this is normal if some browsers are locked): {e}")
        
    # Some older versions of browser_cookie3 need explicit browser calls
    if not bilibili_cookies:
        print("Trying specific browsers...")
        browsers = [
            browser_cookie3.chrome,
            browser_cookie3.safari,
            browser_cookie3.firefox,
            browser_cookie3.edge,
        ]
        for b in browsers:
            try:
                cj = b(domain_name='.bilibili.com')
                for cookie in cj:
                    bilibili_cookies[cookie.name] = cookie.value
                if bilibili_cookies:
                    print(f"Successfully extracted from {b.__name__}!")
                    break
            except Exception:
                pass
                
    if not bilibili_cookies:
        print("❌ Could not find any Bilibili cookies.")
        print("Please make sure you are logged into https://www.bilibili.com on your main browser.")
        return False
        
    print(f"Found {len(bilibili_cookies)} Bilibili cookies.")
    
    # Check for important auth cookies
    if 'SESSDATA' in bilibili_cookies:
        print("✅ Found SESSDATA (Auth Cookie)")
    else:
        print("⚠️ Warning: Did not find SESSDATA. You might not be logged in.")
        
    cookie_path = Path(__file__).parent / "bilibili_cookies.txt"
    with open(cookie_path, 'w') as f:
        json.dump(bilibili_cookies, f, indent=2)
        
    print(f"🎉 Successfully saved cookies to {cookie_path}!")
    return True

if __name__ == "__main__":
    extract_bilibili_cookies()
