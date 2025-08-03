# *******************************************************************************************
# File Name     : bls_captcha_solver.py
# Description   : Automates login and solves iframe-based CAPTCHA via screenshot + crop (EasyOCR+Tesseract)
# Author        : Aniket Pathare (refined by ChatGPT)
# Date Modified : 2025-05-22
# *******************************************************************************************

import time
import re
import cv2
import os
import numpy as np
from io import BytesIO
from PIL import Image
import pytesseract
import easyocr
import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver import ActionChains

# --- Configuration ---
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
CHROMEDRIVER_PATH         = r"C:\Users\Autom\PycharmProjects\Python_Practice\chromedriver.exe"
LOGIN_URL                 = "https://ireland.blsspainglobal.com/Global/account/login"
USERNAME                  = "mnssutar@gmail.com"
PASSWORD                  = "Automate12#"

# === Your confirmed coordinates (1920x1080, maximized, no zoom) ===
LEFT   = 780   # X of top-left corner of crop (INCLUDES instruction!)
TOP    = 50   # Y of top-left
RIGHT  = 1100  # X of bottom-right
BOTTOM = 460   # Y of bottom-right
INSTRUCTION_HEIGHT = 70 #Pixels, approx height of the text line

# Where to save screenshots:
SAVE_DIR = r"C:\Users\Autom\PycharmProjects\Python_Practice\GridSS"
os.makedirs(SAVE_DIR, exist_ok=True)

def timestamp():
    """Return a unique timestamp string for filenames."""
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")

def solve_bls_captcha():
    service = Service(CHROMEDRIVER_PATH)
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    driver  = webdriver.Chrome(service=service, options=options)
    actions = ActionChains(driver)
    reader = easyocr.Reader(['en'], gpu=False)

    try:
        # --- Login ---
        driver.get(LOGIN_URL)
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.TAG_NAME, "body")))

        # Fill email
        email_in = next(e for e in driver.find_elements(By.XPATH, "//input[contains(@id,'UserId')]") if e.is_displayed())
        driver.execute_script("arguments[0].removeAttribute('disabled')", email_in)
        email_in.clear()
        email_in.send_keys(USERNAME)

        # Fill password
        pw_in = next(e for e in driver.find_elements(By.XPATH, "//input[contains(@id,'Password')]") if e.is_displayed())
        driver.execute_script("arguments[0].removeAttribute('disabled')", pw_in)
        pw_in.clear()
        pw_in.send_keys(PASSWORD)

        # Submit to trigger CAPTCHA
        driver.find_element(By.ID, "btnVerify").click()

        # --- Maximize the CAPTCHA window ---
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "a[aria-label='window-Maximize']"))
        ).click()

        # --- Switch into the CAPTCHA iframe ---
        WebDriverWait(driver, 10).until(
            EC.frame_to_be_available_and_switch_to_it((By.CSS_SELECTOR, "iframe.k-content-frame"))
        )

        # --- Full-page screenshot ---
        time.sleep(2)  # Wait for window to animate open
        full_png = driver.get_screenshot_as_png()
        full_img = Image.open(BytesIO(full_png))

        ts = timestamp()

        # --- Crop out the INSTRUCTION area ---
        instruction_crop = full_img.crop((LEFT, TOP, RIGHT, TOP + INSTRUCTION_HEIGHT))
        instruction_path = os.path.join(SAVE_DIR, f"instruction_crop_{ts}.png")
        instruction_crop.save(instruction_path)
        print(f"[INFO] Saved instruction crop as {instruction_path}")

        # Try both Tesseract and EasyOCR for the instruction text:
        instruction_text = pytesseract.image_to_string(instruction_crop, config="--psm 7").strip()
        if not instruction_text or "number" not in instruction_text:
            # Fallback to EasyOCR
            easyocr_results = reader.readtext(np.array(instruction_crop))
            instruction_text = " ".join([res[1] for res in easyocr_results]).strip()
        print(f"[DEBUG] Instruction OCR got: {instruction_text}")

        m = re.search(r"number\s+(\d+)", instruction_text)
        if not m:
            raise RuntimeError("Could not parse target number")
        target = m.group(1)
        print(f"🔍 Target number: {target}")

        # --- Crop the grid area ---
        grid_img = full_img.crop((LEFT, TOP + INSTRUCTION_HEIGHT, RIGHT, BOTTOM))
        grid_path = os.path.join(SAVE_DIR, f"grid_crop_{ts}.png")
        grid_img.save(grid_path)
        print(f"[INFO] Saved grid crop as {grid_path}")

        cv_img = cv2.cvtColor(np.array(grid_img), cv2.COLOR_RGB2BGR)
        h, w = cv_img.shape[:2]
        ch, cw = h // 3, w // 3
        matches = []

        # --- Use EasyOCR (preferred) per cell ---
        for r in range(3):
            for c in range(3):
                cell = cv_img[r*ch:(r+1)*ch, c*cw:(c+1)*cw]
                cell_img = Image.fromarray(cv2.cvtColor(cell, cv2.COLOR_BGR2RGB))
                # Save cell image for debug (optional)
                cell_path = os.path.join(SAVE_DIR, f"cell_{r}{c}_{ts}.png")
                cell_img.save(cell_path)
                # Try both OCRs
                result_easyocr = reader.readtext(np.array(cell_img), detail=0)
                result_tess = pytesseract.image_to_string(cell_img, config="--psm 6 digits").strip()
                # Prioritize EasyOCR, fallback to tesseract if no result
                num = result_easyocr[0] if result_easyocr else re.sub(r"\D", "", result_tess)
                print(f"[{r},{c}] OCR (EasyOCR) → {result_easyocr} | Tesseract: {result_tess}")
                if num == target:
                    matches.append((r, c))

        if not matches:
            raise RuntimeError("⚠️ No matching boxes found via OCR")

        # --- Click each matching cell by calculating coordinates ---
        for (r, c) in matches:
            # Center coordinates of the cell (relative to the page)
            cx = LEFT + c*cw + cw/2
            cy = TOP + INSTRUCTION_HEIGHT + r*ch + ch/2
            actions.move_by_offset(cx, cy).click().perform()
            actions.reset_actions()
            print(f"🖱 Clicked at ({cx:.1f}, {cy:.1f})")
            time.sleep(1.2)

        # --- Submit the selection ---
        submit_div = driver.find_element(By.XPATH, "//div[@onclick='onSubmit();']")
        submit_div.click()
        print("🚀 CAPTCHA submitted.")

        driver.switch_to.default_content()
        time.sleep(2)

    finally:
        #driver.quit()
        print("✅ Browser closed.")

if __name__ == "__main__":
    solve_bls_captcha()
