import fitz
import os

def create_pdf(filename):
    # Create a new PDF document
    doc = fitz.open()
    page = doc.new_page()
    
    # Define some coordinates and text
    # We use standard fonts
    title = "Dr. YSR Aarogyasri Health Scheme - 2024"
    content = """
    Aarogyasri is a unique flagship health scheme and an asset for the poor. 
    It provides financial security to families below the poverty line for medical treatment.
    
    Key Benefits:
    1. Cashless treatment up to 5 lakh rupees per family per year.
    2. Over 2,436 medical and surgical procedures covered.
    3. Treatment available in both Government and Private empanelled hospitals.
    4. Post-treatment medication and follow-up consultation included.
    
    Eligibility:
    - Families with annual income less than Rs. 5.00 Lakhs.
    - Residents of Andhra Pradesh.
    - White Ration Card holders.
    
    This is an automated test document for TeluGuard AI.
    """
    
    # Insert Title
    page.insert_text((50, 50), title, fontname="helv", fontsize=18, color=(0, 0, 0.5))
    
    # Insert Body Text
    page.insert_textbox((50, 100, 550, 500), content, fontname="helv", fontsize=12, color=(0, 0, 0))
    
    # Save the PDF
    doc.save(filename)
    doc.close()
    print(f"Successfully created: {filename}")

if __name__ == "__main__":
    output_path = r"c:\Users\CHANDU\OneDrive\Desktop\Project\Aarogyasri_Scheme.pdf"
    create_pdf(output_path)
