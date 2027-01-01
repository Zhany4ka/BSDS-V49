class Debugger:
    @staticmethod
    def error(message, *details):
        print("[ERROR]", message, *details)

    @staticmethod
    def warning(message, *details):
        print("[WARNING]", message, *details)
