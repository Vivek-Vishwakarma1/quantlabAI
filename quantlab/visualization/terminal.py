import pandas as pd
from rich.console import Console
from rich.table import Table
from rich import box

console = Console()


def display_dataframe(
    df: pd.DataFrame,
    title: str = "QuantLab AI Results",
) -> None:

    table = Table(
        title=title,
        box=box.ROUNDED,
        header_style="bold cyan",
        show_lines=True,
    )

    for column in df.columns:
        table.add_column(
            str(column).replace("_", " ").title(),
            justify=(
                "right"
                if pd.api.types.is_numeric_dtype(df[column])
                else "left"
            ),
        )

    for row in df.itertuples(index=False, name=None):

        formatted_row = []

        for value in row:

            if pd.isna(value):
                formatted_row.append("[dim]N/A[/dim]")

            elif isinstance(value, float):
                formatted_row.append(f"{value:,.4f}")

            else:
                formatted_row.append(str(value))

        table.add_row(*formatted_row)

    console.print(table)