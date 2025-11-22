import os
from pypdf import PdfReader, PdfWriter

def batch_split_all_pdfs(work_dir, chunk_size=50):
    """
    自动扫描当前文件夹下的所有 PDF，并进行批量切割。
    """
    # 获取当前目录下所有的 PDF 文件列表
    files = [f for f in os.listdir(work_dir) if f.lower().endswith('.pdf')]
    
    if not files:
        print("当前文件夹里没有找到 PDF 文件！请确认脚本位置。")
        return

    print(f"发现 {len(files)} 个 PDF 文件，准备开始处理...\n")

    # 创建一个总的输出目录，把所有结果都放这里面，保持整洁
    base_output_dir = os.path.join(work_dir, "切割完成的文件")
    if not os.path.exists(base_output_dir):
        os.makedirs(base_output_dir)

    # --- 开始循环处理每一个文件 ---
    for filename in files:
        file_path = os.path.join(work_dir, filename)
        
        try:
            reader = PdfReader(file_path)
            total_pages = len(reader.pages)
            
            # 获取文件名（不带后缀），用来创建专属子文件夹
            file_name_no_ext = os.path.splitext(filename)[0]
            # 为这本书创建一个单独的文件夹
            book_output_dir = os.path.join(base_output_dir, file_name_no_ext)
            
            if not os.path.exists(book_output_dir):
                os.makedirs(book_output_dir)

            print(f"正在处理: 《{filename}》 (共 {total_pages} 页)...")

            # 开始切割这本书
            for i in range(0, total_pages, chunk_size):
                writer = PdfWriter()
                end_page = min(i + chunk_size, total_pages)
                
                for page_num in range(i, end_page):
                    writer.add_page(reader.pages[page_num])
                
                # 生成分片文件名，例如: 中国地理学史_part_1.pdf
                chunk_number = i // chunk_size + 1
                output_filename = f"{file_name_no_ext}_part_{chunk_number}.pdf"
                output_path = os.path.join(book_output_dir, output_filename)
                
                with open(output_path, "wb") as out_file:
                    writer.write(out_file)
            
            print(f"  -> 完成！文件保存在: /切割完成的文件/{file_name_no_ext}/\n")

        except Exception as e:
            print(f"  -> 处理《{filename}》时出错: {e}\n")

    print("所有文件处理完毕！")

if __name__ == "__main__":
    # 获取脚本所在的当前目录
    current_folder = os.getcwd()
    
    # 默认每 50 页切一刀，你可以改这里
    batch_split_all_pdfs(current_folder, chunk_size=100)