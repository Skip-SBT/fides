"""Pydantic models for extraction results. (Block 3)"""
from pydantic import BaseModel, Field, model_validator


class ExtractedField(BaseModel):
    """One extracted term with its supporting quote."""
    found: bool = Field(description="True if the contract states this term, false otherwise.")
    value: str | None = Field(description="The answer in short form, or null when not found.")
    quote: str | None = Field(description="Copied word for word from one continuous passage, no omissions, "
                                          "no ellipses, no corrections of typos.")

    @model_validator(mode="after")
    def check_consistency(self):
        """Reject combinations of found, value and quote that contradict each other."""
        if self.found:
            if not self.value or not self.value.strip() or not self.quote or not self.quote.strip():
                raise ValueError("found is true, but value or quote is missing")
        else:
            if self.value and self.value.strip() or self.quote and self.quote.strip():
                raise ValueError("found is false, but value or quote is set")
        return self


class Extraction(BaseModel):
    """The three fields extracted from one contract."""
    parties: ExtractedField = Field(description="The two or more parties who signed the contract, names separated by semicolons")
    governing_law: ExtractedField = Field(description="Which state or country's law governs the contract.")
    notice_to_terminate_renewal: ExtractedField = Field(description="The notice period required to stop the contract "
                                                                    "from renewing. Answer format: number of "
                                                                    "days/months/years. Not included: cure periods "
                                                                    "for breach, force majeure notice, "
                                                                    "general termination for convenience")
