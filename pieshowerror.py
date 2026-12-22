class PieShowException(Exception):
    def __init__(self, err_state):
        self.err_state = err_state
