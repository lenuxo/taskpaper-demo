"""测试LLM客户端模块"""

import pytest
from unittest.mock import Mock, patch
from src.llm_client import LLMClient


class TestLLMClient:
    """LLM客户端测试类"""

    def test_init_with_api_key(self):
        """测试使用API密钥初始化"""
        client = LLMClient(api_key="test_key")
        assert client.model == "kimi-k2-0905-preview"
        assert client.temperature == 0.6

    def test_init_without_api_key_raises_error(self, monkeypatch):
        """测试没有API密钥时抛出错误"""
        monkeypatch.delenv("KIMI_API_KEY", raising=False)
        with pytest.raises(ValueError, match="API密钥未设置"):
            LLMClient(api_key=None)

    def test_init_with_custom_parameters(self):
        """测试使用自定义参数初始化"""
        client = LLMClient(
            api_key="test_key",
            base_url="https://custom.api.com/v1",
            model="custom-model",
            temperature=0.8
        )
        assert client.model == "custom-model"
        assert client.temperature == 0.8

    @patch("src.llm_client.OpenAI")
    def test_clean_response_with_code_blocks(self, mock_openai):
        """测试清理包含代码块的响应"""
        client = LLMClient(api_key="test_key")

        # 测试带代码块的响应
        response_with_block = "```taskpaper\nProject:\n\t- Task\n```"
        cleaned = client._clean_response(response_with_block)
        assert "```" not in cleaned
        assert "Project:" in cleaned

    @patch("src.llm_client.OpenAI")
    def test_clean_response_without_code_blocks(self, mock_openai):
        """测试清理不包含代码块的响应"""
        client = LLMClient(api_key="test_key")

        response_clean = "Project:\n\t- Task @tag"
        cleaned = client._clean_response(response_clean)
        assert cleaned == response_clean.strip()

    @patch("src.llm_client.OpenAI")
    def test_clean_response_with_leading_trailing_backticks(self, mock_openai):
        """测试清理前后有反引号的响应"""
        client = LLMClient(api_key="test_key")

        response = "```\nProject:\n\t- Task\n```"
        cleaned = client._clean_response(response)
        assert cleaned.strip() == "Project:\n\t- Task"

    def test_process_taskpaper_mock_api(self, monkeypatch):
        """测试TaskPaper处理功能（使用mock API）"""
        # 设置mock API密钥
        monkeypatch.setenv("KIMI_API_KEY", "test_key")

        # Mock OpenAI客户端
        mock_completion = Mock()
        mock_completion.choices = [Mock()]
        mock_completion.choices[0].message.content = "Project:\n\t- Updated task @done"

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_completion

        with patch("src.llm_client.OpenAI", return_value=mock_client):
            client = LLMClient()
            result = client.process_taskpaper(
                system_prompt="You are a helper",
                user_prompt="Process this"
            )

        assert result == "Project:\n\t- Updated task @done"
        mock_client.chat.completions.create.assert_called_once()

    def test_process_taskpaper_api_error(self, monkeypatch):
        """测试API调用失败的情况"""
        monkeypatch.setenv("KIMI_API_KEY", "test_key")

        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        with patch("src.llm_client.OpenAI", return_value=mock_client):
            client = LLMClient()
            with pytest.raises(Exception, match="调用Kimi API失败"):
                client.process_taskpaper(
                    system_prompt="You are a helper",
                    user_prompt="Process this"
                )

    def test_process_taskpaper_stream_mock_api(self, monkeypatch):
        """测试流式TaskPaper处理功能（使用mock API）"""
        monkeypatch.setenv("KIMI_API_KEY", "test_key")

        # 创建mock流式响应（模拟多个chunk）
        mock_chunks = [
            Mock(choices=[Mock(delta=Mock(content="Project:"))]),
            Mock(choices=[Mock(delta=Mock(content="\n\t- Task 1"))]),
            Mock(choices=[Mock(delta=Mock(content=" @done"))]),
            Mock(choices=[Mock(delta=Mock(content="\n\t- Task 2"))]),
            Mock(choices=[Mock(delta=Mock(content=None))]),  # 最后一个chunk可能为None
        ]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = iter(mock_chunks)

        with patch("src.llm_client.OpenAI", return_value=mock_client):
            client = LLMClient()
            chunks = list(client.process_taskpaper_stream(
                system_prompt="You are a helper",
                user_prompt="Process this"
            ))

        # 验证返回的chunks
        assert len(chunks) == 4  # None的chunk不应该被yield
        assert chunks[0] == "Project:"
        assert chunks[1] == "\n\t- Task 1"
        assert chunks[2] == " @done"
        assert chunks[3] == "\n\t- Task 2"

        # 验证完整内容
        full_content = "".join(chunks)
        assert "Project:" in full_content
        assert "Task 1" in full_content
        assert "Task 2" in full_content
        assert "@done" in full_content

        # 验证API调用参数
        mock_client.chat.completions.create.assert_called_once()
        call_args = mock_client.chat.completions.create.call_args
        assert call_args[1]["stream"] is True  # 确保启用了流式模式

    def test_process_taskpaper_stream_api_error(self, monkeypatch):
        """测试流式API调用失败的情况"""
        monkeypatch.setenv("KIMI_API_KEY", "test_key")

        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("Stream API Error")

        with patch("src.llm_client.OpenAI", return_value=mock_client):
            client = LLMClient()
            with pytest.raises(Exception, match="调用Kimi API流式输出失败"):
                # 流式方法需要迭代才会执行
                list(client.process_taskpaper_stream(
                    system_prompt="You are a helper",
                    user_prompt="Process this"
                ))

    def test_process_taskpaper_stream_empty_chunks(self, monkeypatch):
        """测试流式API返回空chunk的情况"""
        monkeypatch.setenv("KIMI_API_KEY", "test_key")

        # 模拟返回空chunk或None
        mock_chunks = [
            Mock(choices=[]),
            Mock(choices=[Mock(delta=Mock(content=None))]),
            Mock(choices=[Mock(delta=Mock(content=""))]),
        ]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = iter(mock_chunks)

        with patch("src.llm_client.OpenAI", return_value=mock_client):
            client = LLMClient()
            chunks = list(client.process_taskpaper_stream(
                system_prompt="You are a helper",
                user_prompt="Process this"
            ))

        # 所有chunk都是空的，应该返回空列表
        assert len(chunks) == 0
