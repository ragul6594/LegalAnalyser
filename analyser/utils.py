import os
import re
import PyPDF2
import docx
import google.generativeai as genai

def clean_json_response(response_text):
    """Clean the Gemini API response to ensure it's valid JSON."""
    # Find the start and end of the JSON object
    json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
    if json_match:
        return json_match.group(0)
    return response_text

def extract_text_from_file(file_path):
    """Extract text from PDF, DOCX, or TXT files."""
    if file_path.endswith('.pdf'):
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
        return text
    
    elif file_path.endswith('.docx'):
        doc = docx.Document(file_path)
        text = ""
        for para in doc.paragraphs:
            text += para.text + "\n"
        return text
    
    elif file_path.endswith('.txt'):
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()
    
    else:
        raise ValueError("Unsupported file format. Only PDF, DOCX, and TXT files are supported.")

def analyze_document_with_gemini(text, api_key, context="Indian legal context"):
    """Analyze document text using Gemini Pro API."""
    genai.configure(api_key=api_key)
    
    generation_config = genai.types.GenerationConfig(
        response_mime_type="application/json"
    )
    
    model = genai.GenerativeModel(
        'gemini-1.5-flash',
        generation_config=generation_config
    )
    
    prompt = (
        f"Analyze this legal document in {context}. Identify problematic clauses, "
        "provide page and paragraph references, suggest fixes, and search the internet for relevant **Indian landmark case law judgments**. "
        "Ensure the case law judgments are specific to Indian legal context. "
        "Format the case law judgments as 'Case Name, Citation'. For example: 'Niranjan Shankar Goenka v. The Associated Builders, AIR 1989 SC 1014'. "
        "Also provide an overall document score (0-100). Structure your response as a JSON object with the following keys: "
        "'score' (integer), 'issues' (a list of objects, where each object has 'page', 'paragraph', 'problem', 'suggestion', and 'case_laws' keys), "
        "and 'summary' (a string)."
    )
    
    response = model.generate_content([prompt, text])
    return response.text

def draft_document_with_gemini(doc_type, inputs, api_key, context="Indian legal context"):
    """Draft a legal document using Gemini Pro API."""
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    prompt = (
        f"Draft a {doc_type} document for {context} based on these inputs: {inputs}. "
        "Ensure it complies with current Indian laws and includes all necessary clauses."
    )
    
    response = model.generate_content(prompt)
    return response.text
