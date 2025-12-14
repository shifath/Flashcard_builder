import pandas as pd
import os
import argparse
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER # For text alignment

# --- Font Configuration ---
# For Japanese characters to render correctly, you MUST provide a .ttf font file
# that supports CJK characters and place it in the same directory as this script,
# or provide its full path.

# Example CJK font files: "IPAexGothic.ttf", "arialuni.ttf", "NotoSansCJKjp-Regular.ttf"

# IMPORTANT: Set this variable to the filename (or full path) of your CJK .ttf font file.
#            If set to None or if the file is not found, Japanese characters will NOT render correctly.
CJK_FONT_FILENAME = "IPAexGothic.ttf" # <--- EDIT THIS LINE if your font file is different

REGISTERED_FONT_NAME = 'JapaneseFont' # Name to use in ReportLab

try:
    if CJK_FONT_FILENAME and os.path.exists(CJK_FONT_FILENAME):
        pdfmetrics.registerFont(TTFont(REGISTERED_FONT_NAME, CJK_FONT_FILENAME))
        print(f"Successfully registered '{CJK_FONT_FILENAME}' as '{REGISTERED_FONT_NAME}'.")
    else:
        print(f"Warning: CJK font file '{CJK_FONT_FILENAME}' not found or not specified.")
        print("Please ensure the font file is in the same directory as the script or provide its full path.")
        REGISTERED_FONT_NAME = 'Helvetica' # Fallback to a built-in font for non-CJK text.
        print(f"Using '{REGISTERED_FONT_NAME}' as fallback font. Japanese characters will NOT display correctly.")

except Exception as e:
    print(f"Error during font registration: {e}")
    print(f"Falling back to 'Helvetica'. Japanese characters will NOT display correctly.")
    REGISTERED_FONT_NAME = 'Helvetica' # Final fallback


def parse_csv_for_flashcards(csv_file_path):
    """
    Reads a CSV file and prepares data for flashcards.
    Each row is expected to have at least two columns for front and back.
    Returns a list of [front_text, back_text] pairs.
    """
    try:
        df = pd.read_csv(csv_file_path)
    except FileNotFoundError:
        raise FileNotFoundError(f"Error: CSV file not found at '{csv_file_path}'")
    except Exception as e:
        raise Exception(f"Error reading CSV file: {e}")

    if df.shape[1] < 2:
        raise ValueError("CSV file must have at least two columns for flashcards (front and back).")

    flashcard_pairs = []
    for _, row in df.iterrows():
        front_text = str(row.iloc[0]) # First column
        back_text = str(row.iloc[1])  # Second column
        flashcard_pairs.append([front_text, back_text])
    return flashcard_pairs

import io # Added for BytesIO

def generate_flashcard_pdf(csv_file_path):
    """
    Reads flashcard data from a CSV file, formats its content into a 3x4 grid per A4 page
    (fronts on one page, backs on the next), and outputs a PDF.
    """
    try:
        flashcard_pairs = parse_csv_for_flashcards(csv_file_path)
    except (FileNotFoundError, ValueError, Exception) as e:
        print(f"Error: {e}")
        return

    if not flashcard_pairs:
        print("No flashcard data found to generate PDF.")
        return

    output_buffer = io.BytesIO()
    c = canvas.Canvas(output_buffer, pagesize=A4)
    width, height = A4

    # Margins and cell dimensions
    margin_x = 0.5 * inch
    margin_y = 0.5 * inch
    drawable_width = width - 2 * margin_x
    drawable_height = height - 2 * margin_y

    cols_per_page = 3
    rows_per_page = 4
    items_per_physical_page = cols_per_page * rows_per_page # 12 items on a physical page

    cell_width = drawable_width / cols_per_page
    cell_height = drawable_height / rows_per_page

    # Font settings
    current_font_name = REGISTERED_FONT_NAME
    fixed_font_size = 20 # User requested bigger and fixed font size

    # Create a ParagraphStyle for text wrapping
    paragraph_style = ParagraphStyle(
        name='FlashcardStyle',
        fontName=current_font_name,
        fontSize=fixed_font_size,
        alignment=TA_CENTER,
        leading=fixed_font_size * 1.2 # Line spacing
    )

    total_pairs = len(flashcard_pairs)
    page_num = 0

    for i in range(0, total_pairs, items_per_physical_page):
        # Generate 'front' page
        page_num += 1
        current_cards_for_page = flashcard_pairs[i : i + items_per_physical_page]

        for item_on_page_count, card_pair in enumerate(current_cards_for_page):
            col_idx = item_on_page_count % cols_per_page
            row_idx = item_on_page_count // cols_per_page

            # Calculate the top-left corner of the cell
            cell_x = margin_x + col_idx * cell_width
            cell_y = height - margin_y - (row_idx + 1) * cell_height

            text_to_draw = card_pair[0] # Front text

            # Create Paragraph object
            p = Paragraph(text_to_draw, paragraph_style)

            # Calculate available width and height for wrapping
            wrap_width = cell_width * 0.9 # 90% of cell width for padding
            wrap_height = cell_height * 0.9 # 90% of cell height for padding

            # Wrap the text
            p.wrapOn(c, wrap_width, wrap_height)

            # Calculate position to draw the paragraph (centered horizontally and vertically)
            # drawOn uses bottom-left corner
            draw_x = cell_x + (cell_width - p.width) / 2
            draw_y = cell_y + (cell_height - p.height) / 2

            p.drawOn(c, draw_x, draw_y) # Draw front text

        c.showPage() # End of front page

        # Generate 'back' page
        if current_cards_for_page:
            page_num += 1
            for item_on_page_count, card_pair in enumerate(current_cards_for_page):
                col_idx = item_on_page_count % cols_per_page
                row_idx = item_on_page_count // cols_per_page

                # Calculate the top-left corner of the cell
                cell_x = margin_x + col_idx * cell_width
                cell_y = height - margin_y - (row_idx + 1) * cell_height

                text_to_draw = card_pair[1] # Back text

                # Create Paragraph object
                p = Paragraph(text_to_draw, paragraph_style)

                # Calculate available width and height for wrapping
                wrap_width = cell_width * 0.9 # 90% of cell width for padding
                wrap_height = cell_height * 0.9 # 90% of cell height for padding

                # Wrap the text
                p.wrapOn(c, wrap_width, wrap_height)

                # Calculate position to draw the paragraph (centered horizontally and vertically)
                draw_x = cell_x + (cell_width - p.width) / 2
                draw_y = cell_y + (cell_height - p.height) / 2

                p.drawOn(c, draw_x, draw_y) # Draw back text

            if i + items_per_physical_page < total_pairs:
                c.showPage() # End of back page

    c.save()
    output_buffer.seek(0) # Rewind the buffer to the beginning
    return output_buffer

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert a CSV file into a PDF with 3x4 items per A4 page (front/back).")
    parser.add_argument("csv_file", help="Path to the input CSV file.")
    parser.add_argument("output_pdf", help="Path for the output PDF file.")
    args = parser.parse_args()

    try:
        pdf_buffer = generate_flashcard_pdf(args.csv_file)
        with open(args.output_pdf, "wb") as f:
            f.write(pdf_buffer.read())
        print(f"PDF generated successfully at '{args.output_pdf}'.")
    except (FileNotFoundError, ValueError, Exception) as e:
        print(f"Error generating PDF: {e}")
