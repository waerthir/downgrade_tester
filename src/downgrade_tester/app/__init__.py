"""应用入口。"""

from downgrade_tester.app.bootstrap import DemoContext, build_demo_context
from downgrade_tester.app.demo import main

__all__ = ["DemoContext", "build_demo_context", "main"]
