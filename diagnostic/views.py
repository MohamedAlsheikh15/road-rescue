from django.shortcuts import render, redirect
import base64
import google.generativeai as genai
from django.conf import settings
import os


# إعداد المفتاح من settings
genai.configure(api_key=settings.GEMINI_API_KEY)

# تهيئة الموديل مرة واحدة فقط
model = genai.GenerativeModel(model_name='models/gemini-1.5-flash')


def upload_image(request):
    if request.method == 'POST' and request.FILES.get('image'):
        image = request.FILES['image']

        # قراءة الصورة وتحويلها إلى base64
        image_content = base64.b64encode(image.read()).decode('utf-8')

        prompt = """هذه صورة لعداد سيارة تحتوي على أضواء تحذيرية. 
                    يرجى تحديد ووصف كل ضوء مضاء، وشرح معناه باللغة العربية البسيطة، وذكر ما إذا كان يتطلب اهتمامًا عاجلاً.
                    قدم الإجابات بوضوح ولكل ضوء على حدة."""

        try:
            response = model.generate_content(
                contents=[
                    {
                        "parts": [
                            {"text": prompt},
                            {"inline_data": {"mime_type": image.content_type, "data": image_content}}
                        ]
                    }
                ]
            )

            result_text = response.text

            # حفظ الصورة مؤقتًا لعرضها لاحقًا
            request.session['uploaded_image'] = image_content
            request.session['diagnostic_result'] = result_text

            return redirect('diagnostic:diagnostic_result')

        except Exception as e:
            return render(request, 'diagnostic/upload.html', {'error': str(e)})
        
    return render(request, 'diagnostic/upload.html')


def diagnostic_result(request):
    result = request.session.get('diagnostic_result')
    image_content = request.session.get('uploaded_image')

    if not result or not image_content:
        return redirect('upload_image')  # تأكد إن ده اسم URL موجود عندك

    image_data_uri = f"data:image/jpeg;base64,{image_content}"

    return render(request, 'diagnostic/result.html', {
        'image_data_uri': image_data_uri,
        'result_text': result
    })
