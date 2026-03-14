from dataclasses import dataclass

@dataclass
class Stats:
    page_faults: int = 0
    interrupts: int = 0
    disk_writes: int = 0

    def __iadd__(self, other: "Stats"):
        self.page_faults += other.page_faults
        self.interrupts += other.interrupts
        self.disk_writes += other.disk_writes
        return self
