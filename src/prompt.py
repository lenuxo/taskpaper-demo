"""Prompt模板加载和组装模块"""

from datetime import datetime
from pathlib import Path
from typing import Tuple, List


class PromptManager:
    """管理Prompt模板的加载和组装"""

    def __init__(self, prompts_dir: str | None = None):
        """
        初始化Prompt管理器

        Args:
            prompts_dir: prompts目录路径，默认为项目根目录下的 prompts/
        """
        if prompts_dir is None:
            # 默认prompts目录路径：项目根目录下的 prompts/
            project_root = Path(__file__).parent.parent
            prompts_dir = project_root / "prompts"

        self.prompts_dir = Path(prompts_dir)
        self._system_template = None
        self._user_template = None

    def load_templates(self) -> Tuple[str, str]:
        """
        加载系统提示词和用户提示词模板文件

        Returns:
            (系统提示词模板, 用户提示词模板)的元组

        Raises:
            FileNotFoundError: 模板文件不存在
            IOError: 读取文件失败
        """
        system_path = self.prompts_dir / "system.txt"
        user_path = self.prompts_dir / "user.txt"

        if not system_path.exists():
            raise FileNotFoundError(f"系统提示词文件不存在: {system_path}")
        if not user_path.exists():
            raise FileNotFoundError(f"用户提示词文件不存在: {user_path}")

        try:
            with open(system_path, "r", encoding="utf-8") as f:
                self._system_template = f.read()

            with open(user_path, "r", encoding="utf-8") as f:
                self._user_template = f.read()

            return self._system_template, self._user_template

        except Exception as e:
            raise IOError(f"读取Prompt模板文件失败: {e}")

    def build_context(self) -> str:
        """
        构建上下文信息

        Returns:
            格式化的上下文字符串

        Note:
            此方法设计为可扩展的，后续可以添加更多上下文信息
        """
        context_parts: List[str] = []

        # 添加时间信息
        now = datetime.now()
        context_parts.append(f"• Current datetime: {now.strftime('%Y-%m-%d %H:%M')}")
        context_parts.append("• Timezone: Asia/Singapore")
        context_parts.append(f"• Baseline for relative dates: {now.strftime('%Y-%m-%d')}")

        # TODO: 后续可以在此添加更多上下文信息
        # 例如：
        # - 用户偏好设置
        # - 项目元数据
        # - 历史处理记录摘要
        # context_parts.append("• User preference: ...")

        return "\n".join(context_parts)

    def build_prompts(self, taskpaper_data: str, user_instruction: str) -> Tuple[str, str]:
        """
        组装系统提示词和用户提示词

        Args:
            taskpaper_data: 用户当前的TaskPaper数据
            user_instruction: 用户的处理指令

        Returns:
            (系统提示词, 用户提示词)的元组
        """
        if self._system_template is None or self._user_template is None:
            self.load_templates()

        # 构建上下文信息
        context = self.build_context()

        # 组装用户提示词（替换模板中的占位符）
        user_prompt = self._user_template.format(
            context=context,
            existing_taskpaper=taskpaper_data,
            user_instruction=user_instruction
        )

        # 系统提示词不需要替换占位符，直接返回
        system_prompt = self._system_template

        return system_prompt, user_prompt

    def reload_templates(self) -> Tuple[str, str]:
        """
        重新加载模板文件（用于模板更新后刷新）

        Returns:
            (系统提示词模板, 用户提示词模板)的元组
        """
        self._system_template = None
        self._user_template = None
        return self.load_templates()
