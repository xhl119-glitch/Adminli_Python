# 📦 HomeDepot Guest Order Tracker (v56 - 强力消音版)

> 基于 Selenium 和 undetected_chromedriver 开发的自动化电商订单追踪工具，专为 HomeDepot 无货源电商及代购设计。

## 📖 项目简介

对于经营 HomeDepot (HD) 业务的卖家来说，手动查询订单物流状态（Tracking Number 和预计到达时间）是一项极其繁琐且重复的工作。

本项目提供了一个**全自动化的查单解决方案**，能够批量读取订单号，自动模拟人工操作查询 HD 官网（Guest Order Tracking），绕过基础反爬检测，提取物流单号及预计送达时间，并自动生成独立的 CSV 报表。

**特别优化**：v56 版本修复了 undetected_chromedriver 在 Windows 平台上常见的 `[WinError 6]` 句柄无效报错，实现了静默稳定的退出。

## ✨ 核心功能

*   **🚀 批量自动化查询**：从 `orders.txt` 自动读取 `订单号:邮箱` 列表，无人值守批量运行。
*   **🛡️ 反爬虫对抗**：
    *   使用 `undetected_chromedriver` 绕过 HD 的 WebDriver 检测。
    *   内置 `human_input` 模拟人工键盘输入（随机打字延迟、退格修正），降低风控概率。
    *   智能检测 Access Denied 拦截，并提供手动介入提示。
*   **🔍 智能数据提取**：
    *   **物流单号**：支持从网页文本、跳转链接、URL参数多维度正则提取（兼容 UPS/FedEx 等格式）。
    *   **预计到达时间**：自适应提取 "Arriving by...", "Estimated...", "Processing" 等多种状态文本。
    *   **多窗口处理**：自动处理点击 "Track Delivery" 后弹出的新标签页，抓取完自动关闭。
*   **📂 独立报表生成**：每次运行根据时间戳生成独立的 `.csv` 文件，避免数据混淆。
*   **🔧 稳定性增强**：修复了 Selenium 退出时的进程句柄错误，程序运行更流畅。

## 🛠️ 环境依赖

*   Python 3.8+
*   Google Chrome 浏览器 (需与 chromedriver 版本对应)
*   依赖库：
    ```bash
    pip install undetected-chromedriver selenium pandas
    ```

## 📸 效果展示

### 1. 运行结果 (CSV 报表)
自动提取订单号、邮箱、物流单号 (Tracking Number) 及预计送达时间 (Arrival Date)。可以看到程序成功提取了 `1ZRX...` 开头的 UPS 单号。
![CSV结果展示](images/csv_demo.png)

### 2. 程序运行界面
实时显示查询进度、提取结果及防风控等待时间。日志清晰记录了每一步的操作（Action）、等待（Wait）和结果（Result）。
![终端运行截图](images/console_demo.png)

## 🚀 快速开始

1.  **准备数据**：
    在项目根目录下创建 `orders.txt`，格式如下（一行一条）：
    ```text
    WK10039937:caetlin3431400@hotmail.com
    ```

2.  **运行程序**：
    ```bash
    python "v41_hd_order_tracker(hd查单).py"
    ```
    *(注：请根据实际脚本文件名修改)*

3.  **查看结果**：
    程序运行结束后，会在当前目录生成 `result_YYYYMMDD_HHMMSS.csv` 文件。

## ⚠️ 免责声明

本项目仅供编程学习与技术交流使用，旨在减少重复性劳动。
请勿用于任何商业攻击、大规模爬取或违反 HomeDepot 服务条款的行为。
使用者在使用本工具时产生的一切法律后果由使用者自行承担。

---
**Author:** xhl119
**Tech Stack:** Python, Selenium, undetected_chromedriver

---
### 🚀 Related Tool: Need Product Data? (关联工具：采集神器)

**Looking to scrape prices, inventory & high-res images?**
Check out my comprehensive automation suite for Home Depot.
**想要批量采集价格、库存和高清原图？请查看我的自动化采集套件：**

👉 **[Go to HD Scraper Automation Suite](https://github.com/xhl119-glitch/HD-Scraper-Automation-Suite)**

---