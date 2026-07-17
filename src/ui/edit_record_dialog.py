"""编辑检测记录对话框"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QComboBox, QTextEdit,
)
from PyQt5.QtCore import Qt
from ui_system.tokens import SPACING, TYPOGRAPHY
from ui_system.widgets.buttons import PrimaryButton, SecondaryButton


class EditRecordDialog(QDialog):
    """管理员编辑检测记录"""

    def __init__(self, record: dict, model_config: dict, parent=None):
        super().__init__(parent)
        self.record = record
        self.model_config = model_config
        self.modified_data = {}
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle(f"编辑检测记录 #{self.record['id']}")
        self.setMinimumSize(460, 410)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(SPACING.md)
        layout.setContentsMargins(SPACING.xl, SPACING.xl, SPACING.xl, SPACING.lg)

        title = QLabel("复核检测记录")
        title_font = title.font()
        title_font.setPointSize(TYPOGRAPHY.section)
        title_font.setWeight(600)
        title.setFont(title_font)
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(SPACING.md)
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)

        # 车型
        vehicles = list(self.model_config.get("models", {}).keys())
        self.combo_vehicle = QComboBox()
        self.combo_vehicle.addItems(vehicles)
        current_vehicle = self.record.get("vehicle", "")
        if current_vehicle in vehicles:
            self.combo_vehicle.setCurrentText(current_vehicle)
        self.combo_vehicle.currentTextChanged.connect(self._on_vehicle_changed)
        form.addRow("车型：", self.combo_vehicle)

        # 加工内容
        self.combo_content = QComboBox()
        self._update_content_combo()
        form.addRow("加工内容：", self.combo_content)

        # 检测结果
        self.combo_result = QComboBox()
        self.combo_result.addItem("不合格", 0)
        self.combo_result.addItem("合格", 1)
        current_class = self.record.get("class_id", 1)
        self.combo_result.setCurrentIndex(0 if current_class == 0 else 1)
        form.addRow("检测结果：", self.combo_result)

        # 置信度（只读）
        confidence = self.record.get("confidence", 0) * 100
        label_conf = QLabel(f"{confidence:.1f}%")
        label_conf.setProperty("muted", True)
        form.addRow("置信度：", label_conf)

        layout.addLayout(form)

        # 备注
        layout.addWidget(QLabel("备注："))
        self.edit_remark = QTextEdit()
        self.edit_remark.setPlaceholderText("管理员备注（可选）")
        self.edit_remark.setMaximumHeight(80)
        current_remark = self.record.get("remark", "")
        self.edit_remark.setPlainText(current_remark)
        layout.addWidget(self.edit_remark)

        # 最后修改信息
        if self.record.get("reviewed_by"):
            info = f"最后复核：用户 #{self.record['reviewed_by']} 于 {self.record.get('reviewed_at', '未知')}"
            label_info = QLabel(info)
            label_info.setProperty("muted", True)
            layout.addWidget(label_info)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_cancel = SecondaryButton("取消")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        btn_save = PrimaryButton("保存修改")
        btn_save.clicked.connect(self._do_save)
        btn_layout.addWidget(btn_save)

        layout.addLayout(btn_layout)

    def _on_vehicle_changed(self):
        self._update_content_combo()

    def _update_content_combo(self):
        vehicle = self.combo_vehicle.currentText()
        self.combo_content.clear()
        models = self.model_config.get("models", {})
        if vehicle in models:
            contents = list(models[vehicle].keys())
            self.combo_content.addItems(contents)
            current_content = self.record.get("content", "")
            if current_content in contents:
                self.combo_content.setCurrentText(current_content)

    def _do_save(self):
        self.modified_data = {
            "vehicle": self.combo_vehicle.currentText(),
            "content": self.combo_content.currentText(),
            "class_id": self.combo_result.currentData(),
            "class_name": self.record.get("class_name", ""),
            "remark": self.edit_remark.toPlainText().strip(),
        }
        self.accept()

    def get_modified_data(self) -> dict:
        return self.modified_data
