import os
import json
import time
import requests

# ================= 核心配置 (请仔细核对) =================
# 1. 你的 Token (把 eyJ... 那一长串粘贴在引号里)
TOKEN = "eyJ0eXBlIjoiSldUIiwiYWxnIjoiSFM1MTIifQ.eyJqdGkiOiI4MjQwMDczNyIsInJvbCI6IlJPTEVfUkVHSVNURVIiLCJpc3MiOiJPcGVuWExhYiIsImlhdCI6MTc2MzgxNzUzOCwiY2xpZW50SWQiOiJsa3pkeDU3bnZ5MjJqa3BxOXgydyIsInBob25lIjoiIiwib3BlbklkIjpudWxsLCJ1dWlkIjoiM2RkMzNiNmQtZTVhOC00MjY2LThjZDMtNGZkNDI4MmE0ZDU0IiwiZW1haWwiOiIiLCJleHAiOjE3NjUwMjcxMzh9.u5C6M-0WajHBifxrQQEDrlxOnmcBwtr_q7o1pdJ4hY-FcAoJe2JdxN3PdJx0EzIl3DH44J42N0wGwCMGa3DdIA"

# 2. 修正后的 API 地址 (跟你的截图保持一致)
# 注意：如果文档侧边栏有专门的“上传接口”，请告诉我，否则我们先试这个
API_URL = "https://mineru.net/api/v4/extract/task"

# 3. 你的文件夹路径
INPUT_FOLDER = r"D:\新建文件夹\桌面\file\切割完成的文件"
OUTPUT_FOLDER = r"D:\新建文件夹\桌面\file\API转换结果"
# =======================================================

def process_pdf(file_path, output_dir):
    filename = os.path.basename(file_path)
    print(f"正在处理: {filename} ...")

    # 构造 Header (严格按照截图: Bearer + 空格 + Token)
    headers = {
        "Authorization": f"Bearer {TOKEN}"
        # 注意：requests 上传文件时会自动设置 Content-Type，不要手动写 application/json
    }

    try:
        with open(file_path, 'rb') as f:
            # 尝试方式 A: 直接作为文件上传 (multipart/form-data)
            # 大多数 API 如果要处理本地文件，都支持这种方式
            files = {'file': f}
            data = {"model_version": "vlm"} # 截图里要求的参数

            response = requests.post(API_URL, headers=headers, files=files, data=data)

        # --- 结果分析 ---
        if response.status_code == 200:
            res_json = response.json()
            code = res_json.get("code")
            
            if code == 0:
                # 成功！获取数据
                data = res_json.get("data", {})
                
                # 情况 1: 它是异步任务，返回了 task_id (可能性很大)
                if "task_id" in data:
                    task_id = data["task_id"]
                    print(f"  -> 任务已提交，ID: {task_id} (需要查询进度，请看下一步提示)")
                    # 如果这里返回的是任务ID，我们需要写另一个脚本来查询结果
                    # 先把它记在日志里
                    with open(os.path.join(output_dir, "task_ids.txt"), "a") as log:
                        log.write(f"{filename}: {task_id}\n")
                
                # 情况 2: 它直接返回了结果 (可能性较小)
                elif "markdown" in data:
                    # 保存 Markdown
                    md_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}.md")
                    with open(md_path, 'w', encoding='utf-8') as f:
                        f.write(data["markdown"])
                    print("  -> 转换成功！Markdown 已保存。")
                    
                    # 保存 JSON
                    json_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}.json")
                    with open(json_path, 'w', encoding='utf-8') as f:
                        json.dump(data, f, ensure_ascii=False, indent=4)

            else:
                print(f"  -> API 报错: {res_json.get('msg')}")
                # 关键诊断：如果报错说 'url is required'，说明它不支持直接上传本地文件
        else:
            print(f"  -> 请求失败: {response.status_code} - {response.text}")

    except Exception as e:
        print(f"  -> 程序出错: {e}")

def main():
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)

    # 遍历文件夹
    for root, dirs, files in os.walk(INPUT_FOLDER):
        for file in files:
            if file.lower().endswith('.pdf'):
                pdf_path = os.path.join(root, file)
                # 保持子目录结构
                rel_path = os.path.relpath(root, INPUT_FOLDER)
                curr_out_dir = os.path.join(OUTPUT_FOLDER, rel_path)
                if not os.path.exists(curr_out_dir):
                    os.makedirs(curr_out_dir)
                
                process_pdf(pdf_path, curr_out_dir)
                time.sleep(1)

if __name__ == "__main__":
    main()