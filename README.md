# Hướng Dẫn Đưa Dự Án Python Lên GitHub An Toàn

Dự án này chứa các script Python kết nối Discord API. Để đẩy mã nguồn lên GitHub một cách an toàn và đúng quy chuẩn, hãy làm theo hướng dẫn dưới đây.

---

## 🔒 1. Bảo mật thông tin (Bắt buộc)

Các file chứa thông tin nhạy cảm như `tokens.txt`, `webhooks.txt`, và `.env` **đã được thêm vào file `.gitignore`**. 

> ⚠️ **Cảnh báo**: Tuyệt đối không commit hoặc push các token hay webhook thực tế lên GitHub repository public. GitHub Secret Scanning sẽ tự động phát hiện và Discord sẽ vô hiệu hóa các token này ngay lập tức.

---

## 🚀 2. Hướng dẫn khởi tạo và Push lên GitHub

Mở Terminal / Command Prompt tại thư mục dự án và chạy các lệnh sau:

```bash
# 1. Khởi tạo Git repository
git init

# 2. Thêm tất cả các file (file trong .gitignore sẽ tự động bị bỏ qua)
git add .

# 3. Tạo commit đầu tiên
git commit -m "Initial commit: Add setup files and gitignore"

# 4. Đổi tên branch mặc định sang main
git branch -M main

# 5. Liên kết với GitHub Repository của bạn (thay URL bên dưới)
git remote add origin https://github.com/USERNAME/REPOSITORY_NAME.git

# 6. Push mã nguồn lên GitHub
git push -u origin main
```

---

## 🛠️ 3. Chạy dự án ở môi trường cục bộ (Local)

1. Cài đặt các phụ thuộc:
   ```bash
   pip install -r requirements.txt
   ```

2. Tạo file cấu hình cục bộ từ mẫu:
   - Copy file `.env.example` thành `.env` và điền cấu hình cần thiết.
