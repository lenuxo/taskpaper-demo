"""测试Prompt管理模块"""

import pytest
from pathlib import Path
from src.prompt import PromptManager


class TestPromptManager:
    """Prompt管理器测试类"""

    def test_init_default_path(self):
        """测试使用默认路径初始化"""
        pm = PromptManager()
        assert pm.prompts_dir == Path.cwd() / "prompts"

    def test_init_custom_path(self):
        """测试使用自定义路径初始化"""
        custom_path = "/custom/prompts"
        pm = PromptManager(prompts_dir=custom_path)
        assert pm.prompts_dir == Path(custom_path)

    def test_load_templates_success(self):
        """测试成功加载模板"""
        pm = PromptManager()
        system_template, user_template = pm.load_templates()
        assert isinstance(system_template, str)
        assert isinstance(user_template, str)
        assert len(system_template) > 0
        assert len(user_template) > 0
        # 检查user模板中的占位符
        assert "{context}" in user_template
        assert "{existing_taskpaper}" in user_template
        assert "{user_instruction}" in user_template

    def test_load_templates_system_file_not_found(self):
        """测试系统提示词文件不存在的情况"""
        pm = PromptManager(prompts_dir="/nonexistent/path")
        with pytest.raises(FileNotFoundError):
            pm.load_templates()

    def test_build_context(self):
        """测试上下文构建功能"""
        pm = PromptManager()
        context = pm.build_context()

        assert isinstance(context, str)
        assert len(context) > 0
        # 检查包含时间信息
        assert "Current datetime:" in context
        assert "Timezone: Asia/Singapore" in context
        assert "Baseline for relative dates:" in context
        # 检查格式（每一行以•开头）
        lines = context.split("\n")
        assert all(line.strip().startswith("•") for line in lines if line.strip())

    def test_build_prompts(self):
        """测试Prompt组装功能"""
        pm = PromptManager()
        system_prompt, user_prompt = pm.build_prompts(
            taskpaper_data="Test Project:\n\t- Test task @tag",
            user_instruction="Add a new task"
        )

        assert isinstance(system_prompt, str)
        assert isinstance(user_prompt, str)
        # 检查用户提示词内容
        assert "Test Project:" in user_prompt
        assert "Test task @tag" in user_prompt
        assert "Add a new task" in user_prompt
        # 检查所有占位符已被替换
        assert "{context}" not in user_prompt
        assert "{existing_taskpaper}" not in user_prompt
        assert "{user_instruction}" not in user_prompt
        # 检查context已包含在用户提示词中
        assert "Current datetime:" in user_prompt
        assert "Timezone:" in user_prompt
        # 系统提示词应该包含TaskPaper编辑器相关内容
        assert "TaskPaper" in system_prompt

    def test_build_prompts_with_empty_data(self):
        """测试空数据的Prompt组装"""
        pm = PromptManager()
        system_prompt, user_prompt = pm.build_prompts("", "test instruction")
        assert isinstance(system_prompt, str)
        assert isinstance(user_prompt, str)
        assert "" in user_prompt  # 空字符串应该被正确插入
        assert "test instruction" in user_prompt
        # 即使数据为空，context也应该被添加
        assert "Current datetime:" in user_prompt

    def test_reload_templates(self):
        """测试重新加载模板"""
        pm = PromptManager()
        template1_system, template1_user = pm.load_templates()
        template2_system, template2_user = pm.reload_templates()
        assert template1_system == template2_system
        assert template1_user == template2_user

    def test_load_asr_template_success(self):
        """测试成功加载ASR版本的模板"""
        pm = PromptManager()
        pm.load_templates(load_asr=True)
        assert pm._user_asr_template is not None
        assert isinstance(pm._user_asr_template, str)
        assert len(pm._user_asr_template) > 0
        # 检查ASR模板中的占位符
        assert "{context}" in pm._user_asr_template
        assert "{existing_taskpaper}" in pm._user_asr_template
        assert "{user_instruction}" in pm._user_asr_template
        # 检查ASR特殊标识
        assert "ASR" in pm._user_asr_template

    def test_load_asr_template_when_file_missing(self):
        """测试ASR模板文件不存在时的行为"""
        # 使用一个不包含user_asr.txt的目录
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建基础模板文件
            system_file = Path(tmpdir) / "system.txt"
            user_file = Path(tmpdir) / "user.txt"
            system_file.write_text("test system")
            user_file.write_text("test user {context}")

            pm = PromptManager(prompts_dir=tmpdir)
            pm.load_templates(load_asr=True)

            # 应该成功加载基础模板，但ASR模板为None
            assert pm._system_template == "test system"
            assert pm._user_template == "test user {context}"
            assert pm._user_asr_template is None

    def test_build_prompts_with_asr_disabled(self):
        """测试不使用ASR版本的prompt组装"""
        pm = PromptManager()
        system_prompt, user_prompt = pm.build_prompts(
            taskpaper_data="Work:\n\t- Task 1",
            user_instruction="完成工作",
            use_asr_prompt=False
        )

        # 检查不包含ASR特殊内容
        assert "ASR" not in user_prompt
        assert "speech-to-text" not in user_prompt
        # 检查占位符被正确替换
        assert "Work:" in user_prompt
        assert "完成工作" in user_prompt

    def test_build_prompts_with_asr_enabled(self):
        """测试使用ASR版本的prompt组装"""
        pm = PromptManager()
        system_prompt, user_prompt = pm.build_prompts(
            taskpaper_data="Work:\n\t- Task 1",
            user_instruction="完成工作",
            use_asr_prompt=True
        )

        # 检查包含ASR特殊内容
        assert "ASR" in user_prompt
        assert "speech-to-text" in user_prompt or "ASR TRANSCRIPTION RULES" in user_prompt
        # 检查占位符被正确替换
        assert "Work:" in user_prompt
        assert "完成工作" in user_prompt

    def test_build_prompts_fallback_to_normal_when_asr_missing(self):
        """测试ASR模板不存在时回退到普通模板"""
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建基础模板文件（不创建user_asr.txt）
            system_file = Path(tmpdir) / "system.txt"
            user_file = Path(tmpdir) / "user.txt"
            system_file.write_text("test system")
            user_file.write_text("test {context} {existing_taskpaper} {user_instruction}")

            pm = PromptManager(prompts_dir=tmpdir)
            system_prompt, user_prompt = pm.build_prompts(
                taskpaper_data="Test:",
                user_instruction="test",
                use_asr_prompt=True
            )

            # 即使请求使用ASR版本，也应该回退到普通版本
            assert "ASR" not in user_prompt
            assert "Test:" in user_prompt
            assert "test" in user_prompt
