"""نقطة تشغيل تطبيق حل المتاهات."""

from __future__ import annotations

import tkinter as tk

from gui import MazeApp


# تشغيل نافذة التطبيق الرئيسية.
def main() -> None:
    """أنشئ نافذة Tkinter وابدأ حلقة الأحداث."""
    root = tk.Tk()
    MazeApp(root)
    root.mainloop()


# تشغيل التطبيق عند استدعاء هذا الملف مباشرة.
if __name__ == "__main__":
    main()
