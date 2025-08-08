from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.conf import settings
from .forms import DocumentForm
from .models import Document
from .utils import extract_text_from_file, analyze_document_with_gemini, draft_document_with_gemini, clean_json_response
import json
import os
import google.generativeai as genai

def upload_document(request):
    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save()
            try:
                # Extract text from uploaded document
                file_path = document.file.path
                text = extract_text_from_file(file_path)
                
                # Analyze document using Gemini API (use default key if not provided)
                api_key = settings.GEMINI_API_KEY
                context = "Indian legal context"
                analysis_result = analyze_document_with_gemini(text, api_key, context)
                
                # Clean and save analysis results
                try:
                    cleaned_result = clean_json_response(analysis_result)
                    document.analysis_result = json.loads(cleaned_result)
                    document.save()
                except json.JSONDecodeError:
                    document.delete()
                    return render(request, 'analyser/upload.html', {
                        'form': form,
                        'error': "Error decoding the analysis response. The API may have returned an invalid format."
                    })
                
                return redirect('analyser:results', document_id=document.id)
            except Exception as e:
                document.delete()
                return render(request, 'analyser/upload.html', {
                    'form': form,
                    'error': f"Error processing document: {str(e)}"
                })
    else:
        form = DocumentForm()
    
    return render(request, 'analyser/upload.html', {'form': form})

def analysis_results(request, document_id):
    document = Document.objects.get(id=document_id)
    return render(request, 'analyser/results.html', {
        'document': document,
        'score': document.analysis_result.get('score', 0),
        'issues': document.analysis_result.get('issues', [])
    })

def chat_interface(request, document_id=None):
    document = None
    if document_id:
        document = Document.objects.get(id=document_id)
    
    if request.method == 'POST':
        user_message = request.POST.get('message', '')
        api_key = settings.GEMINI_API_KEY
        
        chat_history = request.session.get('chat_history', [])
        chat_history.append({'role': 'user', 'content': user_message})
        
        # Prepare context for Gemini
        context = "Indian legal context."
        if document:
            context += f" Analyzing document: {document.file.name}"
        
        prompt = (
            f"User asks: {user_message}\n\n"
            "Provide a helpful response. If a document is being analyzed, use it as context."
        )
        
        # Get response from Gemini
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content([prompt, json.dumps(document.analysis_result) if document else ""])
            
            # Add AI response to chat history
            ai_response = response.text
            chat_history.append({'role': 'assistant', 'content': ai_response})
            
            request.session['chat_history'] = chat_history
        except Exception as e:
            ai_response = f"Error: {str(e)}"
        
        return JsonResponse({'response': ai_response})
    
    return render(request, 'analyser/chat.html', {
        'document': document,
        'chat_history': request.session.get('chat_history', [])
    })

def generate_document(request):
    if request.method == 'POST':
        doc_type = request.POST.get('doc_type', '')
        
        # Collect dynamic fields
        inputs = {key: value for key, value in request.POST.items() if key not in ['csrfmiddlewaretoken', 'doc_type']}
        
        api_key = settings.GEMINI_API_KEY
        
        try:
            context = "Indian legal context"
            document_text = draft_document_with_gemini(doc_type, inputs, api_key, context)
            return render(request, 'analyser/generated_document.html', {
                'doc_type': doc_type,
                'document_text': document_text
            })
        except Exception as e:
            return render(request, 'analyser/generate.html', {
                'error': f"Error generating document: {str(e)}"
            })
    
    return render(request, 'analyser/generate.html')

def fix_document(request, document_id):
    document = Document.objects.get(id=document_id)
    
    if request.method == 'POST':
        api_key = settings.GEMINI_API_KEY
        
        try:
            # Get original text
            file_path = document.file.path
            original_text = extract_text_from_file(file_path)
            
            # Prepare prompt for Gemini
            prompt = (
                "Fix the following legal document based on the analysis provided. "
                "Apply all suggestions and generate the complete, corrected document.\n\n"
                f"Original Document:\n{original_text}\n\n"
                f"Analysis:\n{json.dumps(document.analysis_result)}"
            )
            
            # Get fixed document from Gemini
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(prompt)
            
            # Save fixed text
            document.fixed_text = response.text
            document.save()
            
            return render(request, 'analyser/fixed_document.html', {
                'document': document,
                'fixed_text': document.fixed_text
            })
        except Exception as e:
            return render(request, 'analyser/results.html', {
                'document': document,
                'score': document.analysis_result.get('score', 0),
                'issues': document.analysis_result.get('issues', []),
                'error': f"Error fixing document: {str(e)}"
            })
    
    return redirect('analyser:results', document_id=document.id)
