"""智谱ASR API客户端封装"""

import os
from typing import Optional
import requests


class ASRClient:
    """智谱ASR API客户端封装"""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "glm-asr-2512",
        timeout: int = 30
    ):
        """
        初始化ASR客户端

        Args:
            api_key: API密钥，默认从环境变量ZAI_API_KEY读取
            model: ASR模型名称
            timeout: 请求超时时间（秒）

        Raises:
            ValueError: 未提供API密钥且环境变量也未设置
        """
        if api_key is None:
            api_key = os.getenv("ZAI_API_KEY")

        if not api_key:
            raise ValueError("未设置ZAI_API_KEY环境变量")

        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.api_url = "https://open.bigmodel.cn/api/paas/v4/audio/transcriptions"

    def transcribe(self, audio_path: str) -> str:
        """
        将音频文件转换为文字

        Args:
            audio_path: 音频文件路径

        Returns:
            识别出的文字内容（已去除首尾空白）

        Raises:
            ValueError: 音频文件不存在或格式不支持
            Exception: API调用失败
        """
        # 验证音频文件
        if audio_path is None or not audio_path.strip():
            raise ValueError("音频文件路径不能为空")

        if not os.path.exists(audio_path):
            raise ValueError(f"音频文件不存在: {audio_path}")

        # 验证文件格式
        valid_formats = ('.mp3', '.wav', '.m4a', '.ogg', '.flac')
        if not audio_path.lower().endswith(valid_formats):
            raise ValueError(
                f"不支持的音频格式。支持的格式: {', '.join(valid_formats)}"
            )

        try:
            # 准备请求
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }

            data = {
                "model": self.model,
                "stream": "false"
            }

            # 读取音频文件
            filename = os.path.basename(audio_path)
            with open(audio_path, 'rb') as audio_file:
                files = {
                    "file": (filename, audio_file, "audio/mpeg")
                }

                # 发送请求
                response = requests.post(
                    self.api_url,
                    headers=headers,
                    data=data,
                    files=files,
                    timeout=self.timeout
                )

            # 检查HTTP状态码
            if response.status_code != 200:
                error_detail = self._parse_error_response(response)
                raise Exception(f"ASR API调用失败 ({response.status_code}): {error_detail}")

            # 解析响应
            result = response.json()

            # 提取文字内容（注意：text字段可能包含开头的换行符，需要strip）
            text = result.get("text", "")

            if not text:
                raise Exception("API返回结果为空")

            # 去除首尾空白字符（包括换行符）
            text = text.strip()

            return text

        except requests.exceptions.Timeout:
            raise Exception("语音转换超时，请稍后重试")

        except requests.exceptions.ConnectionError:
            raise Exception("网络连接失败，请检查网络连接")

        except requests.exceptions.RequestException as e:
            raise Exception(f"网络请求失败: {str(e)}")

    def _parse_error_response(self, response: requests.Response) -> str:
        """
        解析错误响应

        Args:
            response: 响应对象

        Returns:
            错误信息字符串
        """
        try:
            error_data = response.json()
            return error_data.get("error", {}).get("message", response.text)
        except Exception:
            return response.text
