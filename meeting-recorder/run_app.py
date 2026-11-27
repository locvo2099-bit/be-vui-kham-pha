"""Điểm khởi chạy cho PyInstaller và cho chạy từ mã nguồn."""
import multiprocessing
import sys

if __name__ == "__main__":
    multiprocessing.freeze_support()
    if "--setup" in sys.argv:
        from bienban.setup_cli import main as setup_main

        sys.exit(setup_main())
    from bienban.app import main

    main()
