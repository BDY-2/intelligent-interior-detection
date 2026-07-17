from services.audit_service import AuditService
from services.auth_service import AuthService
from services.record_service import RecordService
from services.stats_service import StatsService
from ui.data_management_workspace import DataManagementWorkspace
from ui.statistics_workspace import StatisticsWorkspace
from ui.user_management_workspace import UserManagementWorkspace
from ui_system.responsive import STANDARD_METRICS
from utils.config_loader import load_model_config


def test_data_workspace_has_two_level_filter_hierarchy(qtbot, temp_db):
    page = DataManagementWorkspace(
        RecordService(temp_db),
        AuditService(temp_db),
        load_model_config(),
        current_user_id=1,
    )
    qtbot.addWidget(page)
    assert page.filter_panel.objectName() == "RecordFilterPanel"
    assert page.query_button.property("variant") == "primary"
    assert page.clear_button.property("variant") == "secondary"
    assert page.export_button.property("variant") == "ghost"


def test_statistics_kpis_share_compact_height(qtbot, temp_db):
    page = StatisticsWorkspace(StatsService(temp_db))
    qtbot.addWidget(page)
    assert len(page.kpi_cards) == 4
    assert {card.minimumHeight() for card in page.kpi_cards} == {88}
    assert {card.maximumHeight() for card in page.kpi_cards} == {88}


def test_user_workspace_promotes_add_user_action(qtbot, temp_db):
    page = UserManagementWorkspace(
        AuthService(temp_db), AuditService(temp_db), current_user_id=1
    )
    qtbot.addWidget(page)
    assert page.add_user_button.property("variant") == "primary"
    assert page.user_table.alternatingRowColors()
    page.user_table.apply_responsive_metrics(STANDARD_METRICS)
    assert page.user_table.verticalHeader().defaultSectionSize() >= 50
