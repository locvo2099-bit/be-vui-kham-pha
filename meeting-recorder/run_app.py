"""Điểm khởi chạy cho PyInstaller và cho chạy từ mã nguồn."""
import multiprocessing

from bienban.app import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
