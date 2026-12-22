from sqlalchemy.orm import Session


class RegulationDB:
    def __init__(self, session: Session) -> None:
        self.session = session


class RemunerationDB:
    def __init__(self, session: Session) -> None:
        self.session = session
