"""Patient identifiers embedded in official CheXpert image paths."""

import re


def chexpert_patient_id(path: str) -> str | None:
    matches = re.findall(r"(?:^|/)(patient[0-9]+)(?=/|$)", path)
    return matches[0] if len(matches) == 1 else None
