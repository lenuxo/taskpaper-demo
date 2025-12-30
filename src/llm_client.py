"""LLM API调用封装模块"""

import os
from typing import Generator
from openai import OpenAI


class LLMClient:
    """Kimi API客户端封装"""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://api.moonshot.cn/v1",
        model: str = "kimi-k2-0905-preview",
        temperature: float = 0.6
    ):
        """
        初始化LLM客户端

        Args:
            api_key: API密钥，默认从环境变量KIMI_API_KEY读取
            base_url: API基础URL
            model: 使用的模型名称
            temperature: 温度参数，控制输出的随机性
        """
        if api_key is None:
            api_key = os.getenv("KIMI_API_KEY")
            if not api_key:
                raise ValueError(
                    "API密钥未设置，请设置环境变量KIMI_API_KEY"
                )

        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
        )
        self.model = model
        self.temperature = temperature

    def process_taskpaper(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> str:
        """
        处理TaskPaper数据

        Args:
            system_prompt: 系统提示词（包含TaskPaper格式说明）
            user_prompt: 用户提示词（包含数据和处理指令）

        Returns:
            处理后的TaskPaper数据

        Raises:
            Exception: API调用失败
        """
        try:
            # 构建消息列表
            messages = []

            # 只有当system_prompt非空时才添加system消息
            if system_prompt and system_prompt.strip():
                messages.append({"role": "system", "content": system_prompt})

            # 添加user消息
            messages.append({"role": "user", "content": user_prompt})

            # 调用Kimi API
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
            )

            # 提取返回结果
            result = completion.choices[0].message.content

            # 清理结果（移除可能的markdown代码块标记）
            result = self._clean_response(result)

            return result

        except Exception as e:
            raise Exception(f"调用Kimi API失败: {str(e)}")

    def process_taskpaper_stream(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> Generator[str, None, None]:
        """
        流式处理TaskPaper数据（生成器版本）

        Args:
            system_prompt: 系统提示词（包含TaskPaper格式说明）
            user_prompt: 用户提示词（包含数据和处理指令）

        Yields:
            str: 每次生成的内容片段

        Raises:
            Exception: API调用失败
        """
        try:
            # 构建消息列表
            messages = []

            # 只有当system_prompt非空时才添加system消息
            if system_prompt and system_prompt.strip():
                messages.append({"role": "system", "content": system_prompt})

            # 添加user消息
            messages.append({"role": "user", "content": user_prompt})

            # 调用Kimi API（流式模式）
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                stream=True,  # 启用流式输出
            )

            # 逐个yield内容片段
            for chunk in stream:
                if chunk.choices:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        yield delta.content

        except Exception as e:
            raise Exception(f"调用Kimi API流式输出失败: {str(e)}")

    def _clean_response(self, response: str) -> str:
        """
        清理API返回的结果

        移除可能的markdown代码块标记（如```taskpaper或```）

        Args:
            response: 原始返回结果

        Returns:
            清理后的结果
        """
        # 移除开头的代码块标记
        if response.startswith("```"):
            lines = response.split("\n", 1)
            if len(lines) > 1:
                # 移除第一行（```taskpaper 或 ```）
                response = lines[1]
                # 移除结尾的```
                if response.endswith("```"):
                    response = response[:-3].rstrip()

        return response.strip()
