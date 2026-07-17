from ui.knowledge_workspace import KnowledgeWorkspace


def test_knowledge_workspace_uses_source_detail_split(qtbot):
    page = KnowledgeWorkspace(rag_service=None)
    qtbot.addWidget(page)
    page.resize(1180, 696)
    page.show()
    qtbot.wait(30)
    sizes = page.content_splitter.sizes()
    assert 0.27 <= sizes[0] / sum(sizes) <= 0.33
    assert page.source_list.accessibleName() == "知识来源"
    assert page.detail_panel.objectName() == "KnowledgeDetailPanel"
    assert page.save_button.property("variant") == "primary"
