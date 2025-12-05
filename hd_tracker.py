"""
HomeDepot Guest Order Tracker (v56 - PyInstaller打包专用版)
修复: 彻底解决退出时的 [WinError 6] 句柄无效 报错。
适配: 增加打包环境路径判断，增加运行结束暂停防止闪退。
"""

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
import time
import re
import os
import sys
import pandas as pd
import random
from urllib.parse import unquote

# ---------------- CONFIG (已修改适配打包) ----------------
# [关键修改1] 判断运行环境，确保exe能找到旁边的 orders.txt
if getattr(sys, 'frozen', False):
    # 如果是打包后的 exe，路径就是 exe 所在的文件夹
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # 如果是脚本运行，路径就是脚本所在的文件夹
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

INPUT_FILE = os.path.join(BASE_DIR, "orders.txt")
ENTRY_URL = "https://www.homedepot.com/myaccount/guest-order-tracking"


def init_driver():
    options = uc.ChromeOptions()
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--blink-settings=imagesEnabled=true")
    # use_subprocess=True 在打包时有助于隐藏多余的黑框
    driver = uc.Chrome(options=options, use_subprocess=True)
    driver.set_window_size(1280, 900)
    return driver


def load_orders():
    orders = []
    if not os.path.exists(INPUT_FILE): return []
    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line: continue
                if ":" in line:
                    parts = line.split(":")
                    if len(parts) >= 2: orders.append((parts[0].strip(), parts[1].strip()))
    except:
        pass
    return orders


def save_result(data, filepath):
    df = pd.DataFrame([data])
    header = not os.path.exists(filepath)
    try:
        cols = ["Order_ID", "Email", "Tracking_Number", "Arrival_Date", "Time"]
        if header:
            df = df.reindex(columns=cols)
        df.to_csv(filepath, mode='a', header=header, index=False, encoding='utf-8-sig')
        print(f"[SAVE] 单号: {data.get('Tracking_Number', 'N/A')} | 时间: {data.get('Arrival_Date', 'N/A')}")
    except PermissionError:
        print(f"[ERR] 文件 {filepath} 被占用，保存失败！")
    except Exception as e:
        print(f"[ERR] 保存失败: {e}")


def check_captcha(driver):
    try:
        if "access denied" in driver.title.lower():
            print("\n[ALERT] 验证码拦截! 请手动处理...")
            import winsound
            winsound.Beep(1000, 500)
            input(">>> 处理完按回车 <<<")
            time.sleep(2)
            return True
    except:
        pass
    return False


def human_input(element, text):
    try:
        element.click()
    except:
        pass
    time.sleep(0.2)
    element.send_keys(Keys.CONTROL + "a")
    element.send_keys(Keys.BACKSPACE)
    time.sleep(0.2)
    for char in text:
        element.send_keys(char)
        time.sleep(random.uniform(0.05, 0.1))
    time.sleep(0.2)
    element.send_keys(Keys.SPACE)
    time.sleep(0.1)
    element.send_keys(Keys.BACKSPACE)
    time.sleep(0.5)


def extract_delivery_date(driver):
    """抓取预计到达时间"""
    try:
        text_content = driver.find_element(By.TAG_NAME, "body").text
    except:
        return "Extract Error"

    date_patterns = [
        r"(?:Arriving|Arrival|Delivery|Delivered).*?(\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2})",
        r"(?:by|on)\s+(\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday).*?\d{1,2})",
        r"Estimated.*?:?\s*(\b[A-Z][a-z]{2,8}\s+\d{1,2})"
    ]

    for p in date_patterns:
        match = re.search(p, text_content, re.IGNORECASE)
        if match:
            raw_date = match.group(1).replace("\n", " ").strip()
            if len(raw_date) < 30:
                return raw_date

    if "Processing" in text_content or "Preparing" in text_content:
        return "Processing"
    if "Cancelled" in text_content:
        return "Cancelled"
    if "Shipped" in text_content:
        return "Shipped (Date Unknown)"

    return "Date Not Found"


def extract_tracking_number(driver):
    """提取单号"""
    tracking_numbers = set()
    try:
        text_content = driver.find_element(By.TAG_NAME, "body").text
    except:
        return None

    # 1. 文本
    matches = re.findall(r"Tracking\s*#?:?\s*([A-Za-z0-9]{8,25})", text_content, re.IGNORECASE)
    for m in matches: tracking_numbers.add(m)

    # 2. URL
    current_url = unquote(driver.current_url)
    url_patterns = [r'track(?:ing)?/([A-Z0-9]+)', r'tracking_number=([A-Z0-9]+)']
    for p in url_patterns:
        u_matches = re.findall(p, current_url, re.IGNORECASE)
        for m in u_matches:
            if len(m) > 8: tracking_numbers.add(m)

    # 3. 暴力正则
    patterns = [r'\b1Z[A-Z0-9]{16}\b', r'\b(9\d{21})\b', r'\b\d{12,22}\b']
    for p in patterns:
        ms = re.findall(p, text_content)
        for m in ms: tracking_numbers.add(m)

    if not tracking_numbers: return None
    return ", ".join(list(tracking_numbers))


def find_and_click_tracking_button(driver):
    """查找并点击跳转按钮"""
    print("   [SEARCH] 正在查找运单跳转按钮...")
    xpaths = [
        "//button[contains(., 'Track Delivery')]",
        "//a[contains(., 'Track Delivery')]",
        "//span[contains(., 'Track Delivery')]",
        "//button[contains(., 'Track Package')]",
        "//a[contains(., 'Track Package')]",
        "//a[contains(@href, 'tracking') and not(contains(@href, 'guest'))]"
    ]

    found_btn = None
    for xpath in xpaths:
        try:
            btns = driver.find_elements(By.XPATH, xpath)
            for btn in btns:
                if btn.is_displayed():
                    found_btn = btn
                    break
            if found_btn: break
        except:
            continue

    if found_btn:
        print("   [ACTION] 找到追踪按钮，点击跳转...")
        original_window = driver.current_window_handle
        windows_before = driver.window_handles

        try:
            driver.execute_script("arguments[0].click();", found_btn)
        except:
            found_btn.click()

        time.sleep(3)

        windows_after = driver.window_handles
        if len(windows_after) > len(windows_before):
            print("   [INFO] 检测到新窗口，切换中...")
            new_window = [w for w in windows_after if w != original_window][-1]
            driver.switch_to.window(new_window)
            return True
        return True
    else:
        return False


def process_order(driver, order_id, email):
    print(f"\n[START] 正在查询: {order_id}")
    result_data = {"Tracking_Number": None, "Arrival_Date": None}

    try:
        driver.get(ENTRY_URL)
        time.sleep(2.5)
        check_captcha(driver)

        # 1. 输入订单
        try:
            input_order = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "orderNumber")))
            human_input(input_order, order_id)
        except:
            print("   [ERR] 无法加载输入框")
            return "Load Error", "Load Error"

        # 2. 输入邮箱
        input_email = None
        selectors = [(By.ID, "emailAddress"), (By.NAME, "email"), (By.CSS_SELECTOR, "input[type='email']")]
        for by, val in selectors:
            try:
                el = driver.find_element(by, val)
                if el.is_displayed():
                    input_email = el
                    break
            except:
                pass

        if not input_email:
            input_order.send_keys(Keys.TAB)
            time.sleep(0.5)
            try:
                input_email = driver.switch_to.active_element
            except:
                print("   [ERR] 邮箱框未显示")
                return "Email Box Missing", "N/A"
        human_input(input_email, email)

        # 3. 提交
        print("   [ACTION] 点击 Track Order...")
        try:
            submit_btn = driver.find_element(By.XPATH, "//button[contains(., 'Track Order')]")
            driver.execute_script("arguments[0].click();", submit_btn)
        except:
            input_email.send_keys(Keys.ENTER)

        print("   [WAIT] 等待加载...")
        try:
            WebDriverWait(driver, 10).until(lambda d: "delivery-tracker" in d.current_url or "orders" in d.current_url)
        except:
            pass
        time.sleep(2)

        # 第一次尝试抓日期
        pre_date = extract_delivery_date(driver)
        if pre_date and "Date Not Found" not in pre_date and "Processing" not in pre_date:
            result_data["Arrival_Date"] = pre_date

        # 点击按钮
        clicked = find_and_click_tracking_button(driver)

        if clicked:
            time.sleep(2)
            track_num = extract_tracking_number(driver)
            result_data["Tracking_Number"] = track_num if track_num else "Link Found (Check Manually)"

            if not result_data["Arrival_Date"]:
                result_data["Arrival_Date"] = extract_delivery_date(driver)

            if len(driver.window_handles) > 1:
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
        else:
            if not result_data["Arrival_Date"]:
                result_data["Arrival_Date"] = extract_delivery_date(driver)
            result_data["Tracking_Number"] = extract_tracking_number(driver)
            if not result_data["Tracking_Number"]:
                if "Processing" in str(result_data["Arrival_Date"]):
                    result_data["Tracking_Number"] = "Not Shipped Yet"
                elif "Cancelled" in str(result_data["Arrival_Date"]):
                    result_data["Tracking_Number"] = "Cancelled"
                else:
                    result_data["Tracking_Number"] = "Not Found"

        print(f"   [RESULT] 单号: {result_data['Tracking_Number']} | 时间: {result_data['Arrival_Date']}")
        return result_data["Tracking_Number"], result_data["Arrival_Date"]

    except Exception as e:
        print(f"   [ERR] 错误: {e}")
        return "Error", "Error"


def main():
    os.system("title HD查单神器 - 运行中...")  # 设置窗口标题
    print("=== HD 查单小工具 (v56 强力消音打包版) ===")

    # 打印一下当前的搜索路径，方便调试
    print(f"[INFO] 正在读取文件: {INPUT_FILE}")

    orders = load_orders()
    if not orders:
        print(f"[ERR] 未找到订单！请确保 {os.path.basename(INPUT_FILE)} 位于同一目录下，且内容格式正确。")
        # [关键修改2] 找不到文件也要暂停，不然客户看不到报错就闪退了
        input("\n>>> 按回车键退出 <<<")
        return

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    current_output_file = os.path.join(BASE_DIR, f"result_{timestamp}.csv")
    print(f"[INIT] 结果将保存至: {os.path.basename(current_output_file)}")

    driver = init_driver()

    try:
        for order_id, email in orders:
            track_num, arr_date = process_order(driver, order_id, email)

            save_result({
                "Order_ID": order_id,
                "Email": email,
                "Tracking_Number": track_num,
                "Arrival_Date": arr_date,
                "Time": time.strftime("%Y-%m-%d %H:%M:%S")
            }, current_output_file)

            wait_t = random.uniform(3, 5)
            print(f"   [WAIT] 休息 {wait_t:.1f} 秒...")

            try:
                while len(driver.window_handles) > 1:
                    driver.switch_to.window(driver.window_handles[-1])
                    driver.close()
                driver.switch_to.window(driver.window_handles[0])
            except:
                pass

            time.sleep(wait_t)

    except KeyboardInterrupt:
        print("\n[STOP] 用户停止。")
    finally:
        print("[EXIT] 程序运行流程结束。")
        try:
            # 1. 正常关闭
            driver.quit()
        except:
            pass

        # --- [关键补丁] 消除 WinError 6 报错 ---
        try:
            uc.Chrome.__del__ = lambda self: None
        except:
            pass
        # -------------------------------------

        # [关键修改3] 程序结束前暂停，防止黑框秒关
        print("\n" + "=" * 30)
        print("所有任务已完成！")
        input(">>> 请按回车键退出程序 <<<")
        sys.exit(0)


if __name__ == "__main__":
    main()