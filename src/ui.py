"""Gradio UI组件和交互逻辑"""

import gradio as gr
from typing import Tuple, Optional, Generator

from .prompt import PromptManager
from .llm_client import LLMClient
from .asr_client import ASRClient


class TaskPaperUI:
    """TaskPaper AI处理工具的UI控制器"""

    def __init__(self):
        """初始化UI控制器"""
        self.prompt_manager = PromptManager()
        self.llm_client = LLMClient()
        self.asr_client = ASRClient()

        # 存储处理结果（用于接受/拒绝操作）
        self.pending_result: Optional[str] = None

    def process_instruction(
        self, taskpaper_data: str, text_instruction: str, voice_input_path: str | None
    ) -> Tuple[str, str, str, gr.Column]:
        """
        处理用户指令（支持语音一键转换+处理）

        Args:
            taskpaper_data: 当前的TaskPaper数据
            text_instruction: 文字输入的指令
            voice_input_path: 语音音频文件路径（可能为None）

        Returns:
            (状态消息, 处理结果, 识别出的文字, 更新后的结果区组件)的元组
        """
        if not taskpaper_data.strip():
            return "⚠️ 请先输入TaskPaper数据", "", "", gr.update(visible=False)

        # 确定最终使用的指令
        instruction = ""
        transcribed_text = ""

        # 如果有语音输入，先进行ASR转换
        if voice_input_path:
            try:
                status_msg = "🎤 正在转换语音..."
                # TODO: 这里无法返回中间状态，因为Gradio不支持
                # 实际状态会直接在最后返回

                transcribed_text = self.asr_client.transcribe(voice_input_path)
                instruction = transcribed_text.strip()

            except Exception as e:
                error_msg = f"❌ 语音转换失败: {str(e)}"
                return error_msg, "", "", gr.update(visible=False)

        # 如果没有语音或语音转换失败，使用文字输入
        if not instruction:
            instruction = text_instruction.strip() if text_instruction else ""

        if not instruction:
            return "⚠️ 请输入处理指令", "", "", gr.update(visible=False)

        try:
            # 判断是否使用了语音输入，选择合适的prompt版本
            use_asr_prompt = bool(transcribed_text)

            # 组装Prompt
            system_prompt, user_prompt = self.prompt_manager.build_prompts(
                taskpaper_data=taskpaper_data,
                user_instruction=instruction,
                use_asr_prompt=use_asr_prompt,
            )

            # 调用LLM处理
            result = self.llm_client.process_taskpaper(
                system_prompt=system_prompt, user_prompt=user_prompt
            )

            # 保存结果供后续接受/拒绝使用
            self.pending_result = result

            return (
                "✅ 处理完成！请查看结果并选择接受或拒绝",
                result,
                transcribed_text,
                gr.update(visible=True),
            )

        except Exception as e:
            error_msg = f"❌ 处理失败: {str(e)}"
            return error_msg, "", transcribed_text, gr.update(visible=False)

    def process_instruction_stream(
        self, taskpaper_data: str, text_instruction: str, voice_input_path: str | None
    ) -> Generator[Tuple[str, str, str, gr.Column, gr.Column], None, None]:
        """
        流式处理用户指令（生成器版本）

        Args:
            taskpaper_data: 当前的TaskPaper数据
            text_instruction: 文字输入的指令
            voice_input_path: 语音音频文件路径（可能为None）

        Yields:
            Tuple[str, str, str, gr.Column, gr.Column]: (状态消息, 逐步累积的结果, 识别文字, 更新后的结果区组件, 更新后的按钮区组件)
        """
        if not taskpaper_data.strip():
            yield "⚠️ 请先输入TaskPaper数据", "", "", gr.update(visible=False), gr.update(visible=False)
            return

        # 确定最终使用的指令
        instruction = ""
        transcribed_text = ""

        # 如果有语音输入，先进行ASR转换
        if voice_input_path:
            try:
                transcribed_text = self.asr_client.transcribe(voice_input_path)
                instruction = transcribed_text.strip()
            except Exception as e:
                error_msg = f"❌ 语音转换失败: {str(e)}"
                yield error_msg, "", "", gr.update(visible=False), gr.update(visible=False)
                return

        # 如果没有语音或语音转换失败，使用文字输入
        if not instruction:
            instruction = text_instruction.strip() if text_instruction else ""

        if not instruction:
            yield "⚠️ 请输入处理指令", "", "", gr.update(visible=False), gr.update(visible=False)
            return

        try:
            # 判断是否使用了语音输入，选择合适的prompt版本
            use_asr_prompt = bool(transcribed_text)

            # 组装Prompt
            system_prompt, user_prompt = self.prompt_manager.build_prompts(
                taskpaper_data=taskpaper_data,
                user_instruction=instruction,
                use_asr_prompt=use_asr_prompt,
            )

            # 第一个yield：显示开始状态，显示结果区，隐藏按钮区
            yield "🤖 AI正在处理...", "", transcribed_text, gr.update(visible=True), gr.update(visible=False)

            # 调用流式LLM，逐步累积结果
            full_result = ""
            for chunk in self.llm_client.process_taskpaper_stream(
                system_prompt=system_prompt, user_prompt=user_prompt
            ):
                full_result += chunk
                # 流式输出期间，显示结果，隐藏按钮
                yield "🤖 AI正在处理...", full_result, transcribed_text, gr.update(visible=True), gr.update(visible=False)

            # 保存结果供后续接受/拒绝使用
            self.pending_result = full_result

            # 最后一个yield：完成状态，显示结果区和按钮区
            yield "✅ 处理完成！请查看结果并选择接受或拒绝", full_result, transcribed_text, gr.update(visible=True), gr.update(visible=True)

        except Exception as e:
            error_msg = f"❌ 处理失败: {str(e)}"
            yield error_msg, "", transcribed_text, gr.update(visible=False), gr.update(visible=False)

    def transcribe_audio(self, audio_path: str | None) -> Tuple[str, str]:
        """
        将音频转换为文字

        Args:
            audio_path: 音频文件路径

        Returns:
            (状态消息, 识别出的文字)的元组
        """
        if audio_path is None:
            return "⚠️ 请先录制或上传音频", ""

        try:
            # 调用ASR API转换
            text = self.asr_client.transcribe(audio_path)
            return "✅ 转换成功！", text

        except Exception as e:
            error_msg = f"❌ 转换失败: {str(e)}"
            return error_msg, ""

    def accept_result(self, taskpaper_data: str) -> Tuple[str, str, str, gr.Column, gr.Column]:
        """
        接受处理结果

        Args:
            taskpaper_data: 原始的TaskPaper数据（未使用，保持参数一致性）

        Returns:
            (新的TaskPaper数据, 空的结果, 状态消息, 更新后的结果区组件, 更新后的按钮区组件)的元组
        """
        if self.pending_result is None:
            return taskpaper_data, "", "⚠️ 没有可接受的结果", gr.update(visible=False), gr.update(visible=False)

        # 更新TaskPaper数据
        new_data = self.pending_result
        self.pending_result = None

        return new_data, "", "✅ 结果已应用", gr.update(visible=False), gr.update(visible=False)

    def reject_result(self, taskpaper_data: str) -> Tuple[str, str, str, gr.Column, gr.Column]:
        """
        拒绝处理结果

        Args:
            taskpaper_data: 原始的TaskPaper数据

        Returns:
            (原始TaskPaper数据, 空的结果, 状态消息, 更新后的结果区组件, 更新后的按钮区组件)的元组
        """
        if self.pending_result is None:
            return taskpaper_data, "", "⚠️ 没有可拒绝的结果", gr.update(visible=False), gr.update(visible=False)

        # 清空结果，保持原数据
        self.pending_result = None

        return taskpaper_data, "", "✅ 结果已拒绝", gr.update(visible=False), gr.update(visible=False)

    def create_interface(self) -> gr.Blocks:
        """
        创建Gradio界面

        Returns:
            Gradio Blocks对象
        """
        with gr.Blocks(title="TaskPaper AI处理工具") as interface:
            gr.Markdown("# TaskPaper AI 处理工具")
            gr.Markdown("通过自然语言指令快速处理TaskPaper任务列表")

            with gr.Row():
                # 左栏：TaskPaper编辑区
                with gr.Column(scale=6):
                    gr.Markdown("### 📝 TaskPaper数据")
                    taskpaper_input = gr.Textbox(
                        label="TaskPaper编辑器",
                        placeholder="在此输入或粘贴您的TaskPaper数据...\n\n示例格式：\n项目1:\n\t- 完成文档 @工作\n\t- 联系客户 @待办",
                        lines=20,
                    )

                # 右栏：AI操作区
                with gr.Column(scale=4):
                    gr.Markdown("### 🤖 AI处理")

                    # Tab切换：语音/文字输入
                    with gr.Tabs() as input_tabs:
                        # Tab 1: 语音输入（默认）
                        with gr.Tab("🎤 语音输入"):
                            voice_input = gr.Audio(
                                label="音频输入",
                                sources=["microphone", "upload"],
                                type="filepath",
                                format="mp3",
                            )

                            voice_result = gr.Textbox(
                                label="ASR识别结果",
                                placeholder="录音或上传音频后，点击执行处理将自动转换",
                                lines=3,
                            )

                        # Tab 2: 文字输入
                        with gr.Tab("📝 文字输入"):
                            text_instruction = gr.Textbox(
                                label="处理指令",
                                placeholder="例如：将所有标记为 @紧急 的任务移到最前面",
                                lines=3,
                            )

                    # 处理按钮（两个Tab共用）
                    process_btn = gr.Button("🚀 执行处理", variant="primary", size="lg")

                    # 状态显示
                    status_output = gr.Textbox(label="状态", interactive=False, lines=1)

                    # 结果展示区
                    with gr.Column(visible=False) as result_column:
                        result_output = gr.Textbox(
                            label="处理结果", lines=15, interactive=False
                        )

                    # 操作按钮组（独立控制，流式输出完成后才显示）
                    with gr.Column(visible=False) as button_column:
                        with gr.Row():
                            accept_btn = gr.Button("✅ 接受", variant="secondary")
                            reject_btn = gr.Button("❌ 拒绝", variant="stop")

            # 绑定事件处理
            # 处理按钮（接收文字和语音两种输入，语音会自动转换，使用流式输出）
            process_btn.click(
                fn=self.process_instruction_stream,
                inputs=[taskpaper_input, text_instruction, voice_input],
                outputs=[status_output, result_output, voice_result, result_column, button_column],
            )

            accept_btn.click(
                fn=self.accept_result,
                inputs=[taskpaper_input],
                outputs=[taskpaper_input, result_output, status_output, result_column, button_column],
            )

            reject_btn.click(
                fn=self.reject_result,
                inputs=[taskpaper_input],
                outputs=[taskpaper_input, result_output, status_output, result_column, button_column],
            )

        return interface


def create_app() -> gr.Blocks:
    """
    创建并返回Gradio应用

    Returns:
        Gradio Blocks对象
    """
    ui_controller = TaskPaperUI()
    return ui_controller.create_interface()
