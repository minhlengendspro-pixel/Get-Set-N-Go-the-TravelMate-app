import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient

# Nạp biến môi trường từ backend/.env hoặc .env ở thư mục gốc
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
load_dotenv()

# 1. Cấu hình kết nối MongoDB Atlas qua biến môi trường
MONGO_URI = os.getenv("MONGO_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME", "get_set_n_go_db")
COLLECTION_NAME = "Places"

EXCEL_FILE_PATH = "backend/data/DataSet.xlsx"

EXCEL_FILE_PATH = "DataSet.xlsx"


def import_excel_to_mongodb():
    try:
        # 2. Đọc file Excel bằng pandas
        print(f"Đang đọc dữ liệu từ file: {EXCEL_FILE_PATH}...")
        df = pd.read_excel(EXCEL_FILE_PATH)
        
        # Xử lý các ô trống (NaN) thành None để MongoDB nhận diện là kiểu Null thay vì lỗi NaN
        df = df.where(pd.notnull(df), None)
        
        # Chuyển DataFrame thành danh sách các từ điển (mỗi dict tương đương 1 document)
        records = df.to_dict(orient='records')
        
        # 3. Kết nối tới MongoDB Atlas
        if not MONGO_URI:
            raise ValueError("Không tìm thấy MONGO_URI trong biến môi trường hoặc backend/.env")

        print("Đang kết nối tới MongoDB Atlas...")
        client = MongoClient(MONGO_URI)
        db = client[DATABASE_NAME]
        collection = db[COLLECTION_NAME]
        
        # 4. Thêm dữ liệu vào Collection
        print(f"Chuẩn bị đẩy {len(records)} bản ghi vào collection '{COLLECTION_NAME}'...")
        
        # (Tùy chọn) Xóa sạch dữ liệu cũ trong collection trước khi import mới
        # collection.delete_many({}) 
        
        # Insert hàng loạt (bulk insert) để tối ưu hiệu năng
        result = collection.insert_many(records)
        
        print(f"Thành công! Đã thêm {len(result.inserted_ids)} bản ghi vào cơ sở dữ liệu.")
        
    except Exception as e:
        print(f"Đã xảy ra lỗi: {e}")

if __name__ == "__main__":
    import_excel_to_mongodb()