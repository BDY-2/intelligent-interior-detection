from ui.detection_workspace import DetectionWorkspace


class DetectionTab(DetectionWorkspace):
    """Compatibility name for the unified detection workspace."""

    def get_panel(self):
        return self
