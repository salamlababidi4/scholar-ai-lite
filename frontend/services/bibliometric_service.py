import pandas as pd
from io import BytesIO
import pycountry
import re
from collections import Counter
from openpyxl.styles import Font, PatternFill


def extract_countries(df):
    country_names = {}

    for country in pycountry.countries:
        country_names[country.name.casefold()] = country.name

        if hasattr(country, "official_name"):
            country_names[
                country.official_name.casefold()
            ] = country.name

        if hasattr(country, "common_name"):
            country_names[
                country.common_name.casefold()
            ] = country.name

    # Normalize common country names
    country_names.update({
        "usa": "United States",
        "us": "United States",
        "u.s.a.": "United States",
        "united states": "United States",
        "uk": "United Kingdom",
        "united kingdom": "United Kingdom",
        "england": "United Kingdom",
        "scotland": "United Kingdom",
        "wales": "United Kingdom",
        "northern ireland": "United Kingdom",
        "uae": "United Arab Emirates",
        "russia": "Russia",
        "russian federation": "Russia",
        "south korea": "South Korea",
        "korea, republic of": "South Korea",
        "iran": "Iran",
        "iran, islamic republic of": "Iran",
        "turkey": "Türkiye",
        "türkiye": "Türkiye",
        "viet nam": "Vietnam",
        "vietnam": "Vietnam",
        "china": "China",
        "palestine": "Palestine",
        "palestine, state of": "Palestine",
        "taiwan": "Taiwan",
        "czech republic": "Czechia",
        "egypt": "Egypt",
        "syria": "Syria",
        "syrian arab republic": "Syria"
    })

    counts = Counter()

    available_columns = [
        column for column in [
            "Countries",
            "Country",
            "Affiliations",
            "Authors with affiliations"
        ]
        if column in df.columns
    ]

    for _, row in df.iterrows():
        found = set()

        for column in available_columns:
            value = row[column]

            if pd.isna(value):
                continue

            for affiliation in str(value).split(";"):
                affiliation = affiliation.strip()

                if not affiliation:
                    continue

                candidates = [
                    affiliation,
                    affiliation.split(",")[-1].strip()
                ]

                for candidate in candidates:
                    candidate = re.sub(
                        r"\.$", "", candidate
                    ).strip()

                    country = country_names.get(
                        candidate.casefold()
                    )

                    if country:
                        found.add(country)
                        break

            # Prefer explicit country data when available
            if found:
                break

        # Count each country once per publication
        counts.update(found)

    return pd.DataFrame(
        counts.most_common(),
        columns=["Country", "Publications"]
    )


def analyze_bibliometrics(df):
    df = df.copy()
    df.columns = df.columns.str.strip()

    original_count = len(df)

    # Remove duplicate publications using Scopus EID
    if "EID" in df.columns:
        eid = df["EID"].fillna("").astype(str).str.strip()
        valid = eid.ne("")

        df = df.loc[
            ~(valid & eid.duplicated())
        ].copy()

    duplicates_removed = original_count - len(df)

    # Clean citation data
    if "Cited by" not in df.columns:
        df["Cited by"] = float("nan")

    df["Cited by"] = pd.to_numeric(
        df["Cited by"],
        errors="coerce"
    )

    df.loc[
        df["Cited by"] < 0,
        "Cited by"
    ] = float("nan")

    # Clean publication years
    if "Year" in df.columns:
        df["Year"] = pd.to_numeric(
            df["Year"],
            errors="coerce"
        )

        df.loc[
            ~df["Year"].between(1500, 2100),
            "Year"
        ] = float("nan")

        df.loc[
            df["Year"].notna() & (df["Year"] % 1 != 0),
            "Year"
        ] = float("nan")

    # Count unique items per publication
    def count_items(column, separator, label):
        if column not in df.columns:
            return pd.DataFrame(
                columns=[label, "Publications"]
            )

        counts = Counter()

        for value in df[column].dropna():
            items = {
                item.strip()
                for item in str(value).split(separator)
                if item.strip()
            }

            counts.update(items)

        return pd.DataFrame(
            counts.most_common(),
            columns=[label, "Publications"]
        )

    # Publication trends
    if "Year" in df.columns:
        yearly = (
            df.groupby("Year")
            .size()
            .reset_index(name="Publications")
            .sort_values("Year")
        )

        yearly["Year"] = yearly["Year"].astype(int)

        # Citation trends by publication year
        yearly_citations = (
            df.groupby("Year")["Cited by"]
            .sum(min_count=1)
            .reset_index(name="Citations")
            .sort_values("Year")
        )

        yearly_citations["Year"] = (
            yearly_citations["Year"].astype(int)
        )

    else:
        yearly = pd.DataFrame(
            columns=["Year", "Publications"]
        )

        yearly_citations = pd.DataFrame(
            columns=["Year", "Citations"]
        )

    # Citation analysis
    citations = df["Cited by"].dropna()

    total_citations = int(citations.sum())

    average_citations = (
        round(citations.mean(), 2)
        if len(citations) else 0
    )

    median_citations = (
        round(citations.median(), 2)
        if len(citations) else 0
    )

    highest_citations = (
        int(citations.max())
        if len(citations) else 0
    )

    cited_papers = int((citations > 0).sum())
    uncited_papers = int((citations == 0).sum())

    # Dataset H-index
    sorted_citations = sorted(
        citations,
        reverse=True
    )

    h_index = sum(
        citation >= rank
        for rank, citation in enumerate(
            sorted_citations,
            start=1
        )
    )

    # Most cited publications
    top_columns = [
        column for column in [
            "Title",
            "Authors",
            "Year",
            "Cited by",
            "DOI"
        ]
        if column in df.columns
    ]

    top_papers = (
        df.dropna(subset=["Cited by"])
        .sort_values("Cited by", ascending=False)
        [top_columns]
        .head(20)
    )

    # Author analysis
    authors = count_items(
        "Authors",
        ";",
        "Author"
    )

    # Keyword analysis
    keywords = count_items(
        "Author Keywords",
        ";",
        "Keyword"
    )

    # Publication sources
    sources = count_items(
        "Source title",
        ";",
        "Source"
    )

    # Document types
    document_types = count_items(
        "Document Type",
        ";",
        "Document Type"
    )

    # Automatic country extraction
    countries = extract_countries(df)

    # Citation distribution
    citation_distribution = pd.DataFrame({
        "Category": [
            "Uncited Papers",
            "Cited Papers",
            "Missing Citation Data"
        ],
        "Publications": [
            uncited_papers,
            cited_papers,
            len(df) - len(citations)
        ]
    })

    # Summary statistics
    summary = pd.DataFrame({
        "Metric": [
            "Total Publications",
            "Total Citations",
            "Average Citations",
            "Median Citations",
            "Highest Citation Count",
            "Dataset H-index",
            "Unique Author Names",
            "Unique Keywords",
            "Unique Sources",
            "Countries Represented",
            "Papers with Citation Data",
            "Cited Papers",
            "Uncited Papers",
            "Duplicates Removed"
        ],
        "Value": [
            len(df),
            total_citations,
            average_citations,
            median_citations,
            highest_citations,
            h_index,
            len(authors),
            len(keywords),
            len(sources),
            len(countries),
            len(citations),
            cited_papers,
            uncited_papers,
            duplicates_removed
        ]
    })

    return {
        "Summary": summary,
        "Cleaned Data": df,
        "Publication Trends": yearly,
        "Citation Trends": yearly_citations,
        "Citation Distribution": citation_distribution,
        "Top Cited Papers": top_papers,
        "Authors": authors,
        "Keywords": keywords,
        "Sources": sources,
        "Countries": countries,
        "Document Types": document_types
    }


def generate_excel_report(results):
    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        for sheet_name, data in results.items():

            data.to_excel(
                writer,
                sheet_name=sheet_name,
                index=False
            )

            worksheet = writer.sheets[sheet_name]

            # Freeze header row
            worksheet.freeze_panes = "A2"

            # Enable Excel filters
            worksheet.auto_filter.ref = (
                worksheet.dimensions
            )

            # Style headers
            for cell in worksheet[1]:
                cell.font = Font(
                    bold=True,
                    color="FFFFFF"
                )

                cell.fill = PatternFill(
                    "solid",
                    fgColor="1F4E78"
                )

            # Alternating row colors
            for row in worksheet.iter_rows(min_row=2):
                for cell in row:
                    if cell.row % 2 == 0:
                        cell.fill = PatternFill(
                            "solid",
                            fgColor="EAF2F8"
                        )

                    # Keep imported text from becoming
                    # executable Excel formulas
                    if cell.data_type == "f":
                        cell.data_type = "s"

            # Automatically adjust column widths
            for column in worksheet.columns:
                max_length = max(
                    len(
                        str(
                            cell.value
                            if cell.value is not None
                            else ""
                        )
                    )
                    for cell in column
                )

                worksheet.column_dimensions[
                    column[0].column_letter
                ].width = min(
                    max(max_length + 3, 12),
                    60
                )

    output.seek(0)

    return output.getvalue()