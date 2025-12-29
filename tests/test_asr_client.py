"""测试ASR客户端模块"""

import pytest
from unittest.mock import Mock, patch, mock_open
from src.asr_client import ASRClient


class TestASRClient:
    """ASR客户端测试类"""

    def test_init_with_api_key(self):
        """测试使用API密钥初始化"""
        client = ASRClient(api_key="test_key")
        assert client.model == "glm-asr-2512"
        assert client.timeout == 30
        assert client.api_key == "test_key"

    def test_init_without_api_key_raises_error(self, monkeypatch):
        """测试没有API密钥时抛出错误"""
        monkeypatch.delenv("ZAI_API_KEY", raising=False)
        with pytest.raises(ValueError, match="未设置ZAI_API_KEY环境变量"):
            ASRClient(api_key=None)

    def test_init_from_env(self, monkeypatch):
        """测试从环境变量读取API密钥"""
        monkeypatch.setenv("ZAI_API_KEY", "env_key")
        client = ASRClient()
        assert client.api_key == "env_key"

    def test_init_with_custom_parameters(self):
        """测试使用自定义参数初始化"""
        client = ASRClient(
            api_key="test_key",
            model="custom-model",
            timeout=60
        )
        assert client.model == "custom-model"
        assert client.timeout == 60

    @patch("src.asr_client.os.path.exists")
    def test_transcribe_file_not_exists(self, mock_exists):
        """测试文件不存在的情况"""
        mock_exists.return_value = False
        client = ASRClient(api_key="test_key")

        with pytest.raises(ValueError, match="音频文件不存在"):
            client.transcribe("/nonexistent/audio.mp3")

    def test_transcribe_empty_path(self):
        """测试空路径"""
        client = ASRClient(api_key="test_key")

        with pytest.raises(ValueError, match="音频文件路径不能为空"):
            client.transcribe("")

        with pytest.raises(ValueError, match="音频文件路径不能为空"):
            client.transcribe(None)

    @patch("src.asr_client.os.path.exists")
    def test_transcribe_unsupported_format(self, mock_exists):
        """测试不支持的音频格式"""
        mock_exists.return_value = True
        client = ASRClient(api_key="test_key")

        with pytest.raises(ValueError, match="不支持的音频格式"):
            client.transcribe("test.txt")

        with pytest.raises(ValueError, match="不支持的音频格式"):
            client.transcribe("test.docx")

    @patch("src.asr_client.requests.post")
    @patch("src.asr_client.os.path.exists")
    @patch("builtins.open", new_callable=mock_open, read_data=b"fake audio data")
    def test_transcribe_success(self, mock_file, mock_exists, mock_post):
        """测试成功转写"""
        mock_exists.return_value = True

        # Mock API响应
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "created": 1767016766,
            "id": "test_id",
            "request_id": "test_request_id",
            "text": "\n把紧急任务移到前面",
            "usage": {
                "completion_tokens": 10,
                "prompt_tokens": 100,
                "total_tokens": 110
            }
        }
        mock_post.return_value = mock_response

        client = ASRClient(api_key="test_key")
        result = client.transcribe("test.mp3")

        assert result == "把紧急任务移到前面"
        mock_post.assert_called_once()

    @patch("src.asr_client.requests.post")
    @patch("src.asr_client.os.path.exists")
    @patch("builtins.open", new_callable=mock_open, read_data=b"fake audio data")
    def test_transcribe_with_newlines(self, mock_file, mock_exists, mock_post):
        """测试text字段包含换行符的情况"""
        mock_exists.return_value = True

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "text": "\n\n识别内容\n"
        }
        mock_post.return_value = mock_response

        client = ASRClient(api_key="test_key")
        result = client.transcribe("test.wav")

        # 应该去除首尾的换行符
        assert result == "识别内容"

    @patch("src.asr_client.requests.post")
    @patch("src.asr_client.os.path.exists")
    @patch("builtins.open", new_callable=mock_open, read_data=b"fake audio data")
    def test_transcribe_api_error_401(self, mock_file, mock_exists, mock_post):
        """测试API认证失败"""
        mock_exists.return_value = True

        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.json.return_value = {
            "error": {"message": "Invalid API key"}
        }
        mock_post.return_value = mock_response

        client = ASRClient(api_key="test_key")

        with pytest.raises(Exception, match="ASR API调用失败.*Invalid API key"):
            client.transcribe("test.mp3")

    @patch("src.asr_client.requests.post")
    @patch("src.asr_client.os.path.exists")
    @patch("builtins.open", new_callable=mock_open, read_data=b"fake audio data")
    def test_transcribe_api_error_500(self, mock_file, mock_exists, mock_post):
        """测试服务器错误"""
        mock_exists.return_value = True

        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response

        client = ASRClient(api_key="test_key")

        with pytest.raises(Exception, match="ASR API调用失败"):
            client.transcribe("test.mp3")

    @patch("src.asr_client.requests.post")
    @patch("src.asr_client.os.path.exists")
    @patch("builtins.open", new_callable=mock_open, read_data=b"fake audio data")
    def test_transcribe_timeout(self, mock_file, mock_exists, mock_post):
        """测试请求超时"""
        mock_exists.return_value = True
        mock_post.side_effect = pytest.importorskip("requests").exceptions.Timeout()

        client = ASRClient(api_key="test_key")

        with pytest.raises(Exception, match="语音转换超时"):
            client.transcribe("test.mp3")

    @patch("src.asr_client.requests.post")
    @patch("src.asr_client.os.path.exists")
    @patch("builtins.open", new_callable=mock_open, read_data=b"fake audio data")
    def test_transcribe_connection_error(self, mock_file, mock_exists, mock_post):
        """测试网络连接错误"""
        mock_exists.return_value = True
        mock_post.side_effect = pytest.importorskip("requests").exceptions.ConnectionError()

        client = ASRClient(api_key="test_key")

        with pytest.raises(Exception, match="网络连接失败"):
            client.transcribe("test.mp3")

    @patch("src.asr_client.requests.post")
    @patch("src.asr_client.os.path.exists")
    @patch("builtins.open", new_callable=mock_open, read_data=b"fake audio data")
    def test_transcribe_empty_response(self, mock_file, mock_exists, mock_post):
        """测试API返回空结果"""
        mock_exists.return_value = True

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "text": ""
        }
        mock_post.return_value = mock_response

        client = ASRClient(api_key="test_key")

        with pytest.raises(Exception, match="API返回结果为空"):
            client.transcribe("test.mp3")

    def test_parse_error_response_valid_json(self):
        """测试解析JSON格式的错误响应"""
        client = ASRClient(api_key="test_key")

        mock_response = Mock()
        mock_response.json.return_value = {
            "error": {"message": "Invalid request"}
        }

        error_msg = client._parse_error_response(mock_response)
        assert "Invalid request" in error_msg

    def test_parse_error_response_invalid_json(self):
        """测试解析非JSON格式的错误响应"""
        client = ASRClient(api_key="test_key")

        mock_response = Mock()
        mock_response.json.side_effect = Exception("Invalid JSON")
        mock_response.text = "Plain text error"

        error_msg = client._parse_error_response(mock_response)
        assert error_msg == "Plain text error"
