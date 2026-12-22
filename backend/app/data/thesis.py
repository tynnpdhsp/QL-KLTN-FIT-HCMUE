from sqlalchemy.orm import Session


class ThesisDB:
    def __init__(self, session: Session) -> None:
        self.session = session
