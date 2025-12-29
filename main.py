"""TaskPaper AI处理工具 - 应用入口"""

from pathlib import Path
import os
from dotenv import load_dotenv

from src.ui import create_app


def main():
    """主函数：启动Gradio应用"""
    # 加载环境变量
    load_dotenv()

    # 检查KIMI API密钥
    kimi_api_key = os.getenv("KIMI_API_KEY")
    if not kimi_api_key:
        print("⚠️  警告: 未设置KIMI_API_KEY环境变量")
        print("请在.env文件中设置KIMI_API_KEY=your_api_key")
        return

    # 检查ZAI API密钥（语音功能）
    zai_api_key = os.getenv("ZAI_API_KEY")
    if not zai_api_key:
        print("⚠️  提示: 未设置ZAI_API_KEY环境变量，语音输入功能将不可用")
        print("如需使用语音输入，请在.env文件中设置ZAI_API_KEY=your_zai_api_key")

    # SSL配置
    BASE = Path(__file__).resolve().parent
    ssl_certfile = str(BASE / "localhost+2.pem")
    ssl_keyfile = str(BASE / "localhost+2-key.pem")

    # 创建并启动应用
    app = create_app()

    print("🚀 启动TaskPaper AI处理工具...")

    # 根据SSL配置显示不同的访问地址
    if ssl_keyfile and ssl_certfile:
        print("🔒 HTTPS模式启用")
        print(f"📝 访问地址: https://localhost:7861")
    else:
        print("📝 访问地址: http://localhost:7861")

    # 准备launch参数
    launch_kwargs = {
        "server_name": "127.0.0.1",
        "server_port": 7861,
        "show_error": True,
        "ssl_certfile": ssl_certfile,
        "ssl_keyfile": ssl_keyfile,
        "ssl_verify": False,  # 去掉SSL校验，必须添加，否则会报错
    }

    app.launch(**launch_kwargs)


if __name__ == "__main__":
    main()
