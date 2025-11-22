import os
import requests
import urllib3
from dotenv import load_dotenv  # 导入这个库

# 1. 加载保险箱 (.env 文件)
load_dotenv()

# 2. 从保险箱里取出 Token
TOKEN = os.getenv("MINERU_TOKEN")

# 安全检查：如果没取到，直接报错，防止程序空跑
if not TOKEN:
    print("❌ 错误：没找到 Token！请检查你的 .env 文件是否存在，且里面写了 MINERU_TOKEN=...")
    exit(1)

# 下面是之前的配置，不用动
INPUT_FOLDER = r"D:\work\切割完成的文件"  # 记得确认路径对不对
OUTPUT_FOLDER = r"D:\work\API转换结果"
MODEL_VERSION = "vlm"

# 忽略 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- 核心逻辑保持不变 ---
# (为了节省篇幅，这里只写头部。你可以把上一轮我给你的 process_batch_task 函数和 main 函数直接粘在下面)
# 只要保证 TOKEN 变量是通过 os.getenv 获取的即可。
# ===========================================

# 设置请求头
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

# 忽略 SSL 警告 (解决你的 SSLEOFError 报错)
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def process_batch(file_paths, output_dir):
    """处理一批文件"""
    if not file_paths:
        return

    # --- 步骤 1: 获取上传链接 ---
    print(f"\n[1/4] 正在为 {len(file_paths)} 个文件申请上传链接...")
    
    # 构造请求体
    files_info = []
    for path in file_paths:
        files_info.append({
            "name": os.path.basename(path),
            "data_id": os.path.splitext(os.path.basename(path))[0] # 用文件名做ID
        })
    
    payload = {
        "files": files_info,
        "model_version": MODEL_VERSION
    }

    try:
        # 申请上传链接
        resp = requests.post(
            "https://mineru.net/api/v4/file-urls/batch",
            headers=HEADERS,
            json=payload,
            verify=False # 关闭SSL验证以防报错
        )
        
        if resp.status_code != 200 or resp.json().get("code") != 0:
            print(f"❌ 申请链接失败: {resp.text}")
            return

        data = resp.json()["data"]
        batch_id = data["batch_id"]
        upload_urls = data["file_urls"]
        print(f"✅ 申请成功! Batch ID: {batch_id}")

        # --- 步骤 2: 上传文件 ---
        print(f"[2/4] 开始上传文件...")
        for i, path in enumerate(file_paths):
            upload_url = upload_urls[i]
            filename = os.path.basename(path)
            
            with open(path, 'rb') as f:
                # 注意：文档说上传时不需要 Authorization 头，且是 PUT 方法
                # verify=False 用于解决你的 SSL 报错
                up_resp = requests.put(upload_url, data=f, verify=False)
                
                if up_resp.status_code == 200:
                    print(f"  -> 上传成功: {filename}")
                else:
                    print(f"  ❌ 上传失败: {filename} (Code: {up_resp.status_code})")

        # --- 步骤 3: 轮询查询进度 ---
        print(f"[3/4] 等待服务器处理 (系统会自动开始)...")
        
        while True:
            # 查询任务状态
            status_url = f"https://mineru.net/api/v4/extract-results/batch/{batch_id}"
            status_resp = requests.get(status_url, headers=HEADERS, verify=False)
            
            if status_resp.status_code != 200:
                print(f"查询失败，重试中...")
                time.sleep(3)
                continue
                
            res_data = status_resp.json().get("data", {})
            extract_results = res_data.get("extract_result", [])
            
            # 统计状态
            all_done = True
            pending_count = 0
            
            for item in extract_results:
                state = item.get("state")
                if state not in ["done", "failed"]:
                    all_done = False
                    pending_count += 1
            
            if all_done:
                print("✅ 所有文件处理完毕！开始下载结果...")
                break
            else:
                print(f"  ...剩余 {pending_count} 个文件正在处理中，5秒后刷新...")
                time.sleep(5)

        # --- 步骤 4: 下载并解压结果 ---
        print(f"[4/4] 下载结果...")
        for item in extract_results:
            filename = item.get("file_name")
            state = item.get("state")
            zip_url = item.get("full_zip_url")
            
            if state == "done" and zip_url:
                try:
                    # 下载 ZIP
                    print(f"  -> 正在下载: {filename} 的结果包...")
                    zip_resp = requests.get(zip_url, verify=False)
                    
                    # 解压到对应文件夹
                    with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as z:
                        # 创建专属文件夹
                        target_dir = os.path.join(output_dir, os.path.splitext(filename)[0])
                        z.extractall(target_dir)
                        print(f"     已保存至: {target_dir}")
                except Exception as e:
                    print(f"     ❌ 下载/解压失败: {e}")
            else:
                print(f"  ❌ {filename} 处理失败: {item.get('err_msg')}")

    except Exception as e:
        print(f"❌ 发生严重错误: {e}")

def main():
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)

    # 扫描所有 PDF
    all_pdfs = []
    for root, dirs, files in os.walk(INPUT_FOLDER):
        for file in files:
            if file.lower().endswith('.pdf'):
                all_pdfs.append(os.path.join(root, file))
    
    if not all_pdfs:
        print("没有找到 PDF 文件！")
        return

    # API 限制单次最多 50 个 (文档说 200，但为了稳妥我们分批)
    BATCH_SIZE = 10 
    
    for i in range(0, len(all_pdfs), BATCH_SIZE):
        batch_files = all_pdfs[i : i + BATCH_SIZE]
        print(f"\n=== 开始处理第 {i+1} 到 {i+len(batch_files)} 个文件 ===")
        process_batch(batch_files, OUTPUT_FOLDER)

if __name__ == "__main__":
    main()