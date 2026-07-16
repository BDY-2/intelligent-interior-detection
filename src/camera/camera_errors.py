class CameraError(RuntimeError):
    def __init__(self, code: str, message: str, recovery: str = ""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.recovery = recovery


class CameraDependencyError(CameraError): pass
class CameraDeviceNotFound(CameraError): pass
class CameraConnectionError(CameraError): pass
class CameraTimeoutError(CameraError): pass
class CameraFrameError(CameraError): pass
class CameraStateError(CameraError): pass
