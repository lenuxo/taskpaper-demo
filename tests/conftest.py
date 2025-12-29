"""Pytest配置和共享fixtures"""

import pytest
import os
from pathlib import Path


@pytest.fixture
def sample_taskpaper():
    """提供示例TaskPaper数据"""
    return """Projects:
工作:
	- 完成需求文档 @工作 @重要
	- 代码审查 @技术

个人:
	- 购买日用品 @生活
	- 预约体检 @健康"""

@pytest.fixture
def sample_instruction():
    """提供示例处理指令"""
    return "将所有标记为 @重要 的任务移到最前面"


@pytest.fixture
def temp_template_file(tmp_path, monkeypatch):
    """
    创建临时模板文件的fixture
    用于测试不同模板场景
    """
    template_content = """Test Template:
{existing_taskpaper}

Instruction: {user_instruction}

Return only result."""

    template_file = tmp_path / "test_template.txt"
    template_file.write_text(template_content)

    return str(template_file)


@pytest.fixture(autouse=True)
def reset_env(monkeypatch):
    """
    自动应用的fixture：在每个测试前重置环境变量
    防止测试间的环境变量污染
    """
    # 确保测试环境有API密钥（除非测试特意删除它）
    monkeypatch.setenv("KIMI_API_KEY", "test_api_key_for_testing")


@pytest.fixture
def mock_api_response():
    """提供mock的API响应"""
    return {
        "choices": [
            {
                "message": {
                    "content": "Updated Project:\n\t- Task @done"
                }
            }
        ]
    }
