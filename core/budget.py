from dataclasses import dataclass

MXN = "MXN"
MONTH_LIMIT = 30_000
TASK_LIMIT = 5_000
EXPOSURE_LIMIT = 10_000


def money(value: int) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("El monto debe ser un entero no negativo en centavos de MXN")
    return value


@dataclass(frozen=True)
class Budget:
    authorized: int
    confirmed: int
    exposure: int
    held: int
    task_limit: int = TASK_LIMIT
    task_committed: int = 0
    project_exposure: int = 0

    @property
    def available(self) -> int:
        return self.authorized - self.confirmed - self.exposure - self.held

    def allows(self, cents: int) -> bool:
        return (
            cents <= self.available
            and cents <= self.task_limit - self.task_committed
            and cents <= EXPOSURE_LIMIT - max(self.exposure, self.project_exposure)
        )


class BudgetUnavailable(ValueError):
    pass


class InsufficientBudget(ValueError):
    pass
