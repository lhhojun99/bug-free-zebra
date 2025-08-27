import streamlit as st
import google.generativeai as genai
from PIL import Image
import os
from dotenv import load_dotenv
from google.generativeai.types import HarmCategory, HarmBlockThreshold

# .env 파일에서 환경 변수 로드
load_dotenv()

# API 키 설정
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    st.error("API 키가 설정되지 않았습니다. .env 파일에 GOOGLE_API_KEY를 추가해주세요.")
else:
    genai.configure(api_key=api_key)

    # ----------------------------------------------------------------------
    # 건강 지표 계산 함수 (BMI, BMR)
    # ----------------------------------------------------------------------
    def calculate_health_metrics(gender, age, height, weight):
        if height > 0 and weight > 0:
            # BMI 계산 (체질량지수)
            bmi = round(weight / ((height / 100) ** 2), 2)
            if bmi < 18.5:
                bmi_category = "저체중"
            elif 18.5 <= bmi < 23:
                bmi_category = "정상"
            elif 23 <= bmi < 25:
                bmi_category = "과체중"
            else:
                bmi_category = "비만"

            # BMR 계산 (기초대사량 - Mifflin-St Jeor 공식)
            if gender == "남성":
                bmr = round(10 * weight + 6.25 * height - 5 * age + 5)
            else: # 여성
                bmr = round(10 * weight + 6.25 * height - 5 * age - 161)
            
            return bmi, bmi_category, bmr
        return None, None, None

    # ----------------------------------------------------------------------
    # Streamlit 앱 UI 구성
    # ----------------------------------------------------------------------
    st.set_page_config(page_title="개인 맞춤형 건강 레시피 AI", page_icon="🧑‍🍳")

    st.title("🧑‍🍳 개인 맞춤형 건강 레시피 AI")
    st.write("음식 사진과 신체 정보를 바탕으로, 당신만을 위한 건강 레시피를 추천해 드려요!")

    # --- 사용자 정보 입력 섹션 ---
    st.subheader("👤 먼저, 당신의 정보를 알려주세요.")
    col1, col2 = st.columns(2)
    with col1:
        gender = st.radio("성별", ("남성", "여성"), horizontal=True)
        height = st.number_input("키 (cm)", min_value=100, max_value=250, value=170)
    with col2:
        age = st.number_input("나이 (세)", min_value=10, max_value=100, value=30)
        weight = st.number_input("몸무게 (kg)", min_value=30, max_value=200, value=65)

    # --- 이미지 업로드 및 분석 섹션 ---
    st.subheader("📸 다음으로, 재료 사진을 업로드하세요.")
    uploaded_file = st.file_uploader("분석할 음식 재료 사진을 업로드하세요.", type=["jpg", "jpeg", "png"])

    if uploaded_file is not None:
        image = Image.open(uploaded_file)
        st.image(image, caption="업로드된 이미지", use_column_width=True)

        if st.button("나를 위한 건강 레시피 추천받기"):
            # 로딩 스피너
            with st.spinner("AI가 당신의 몸을 분석하고 레시피를 만들고 있어요..."):
                try:
                    # 안전 설정 정의
                    safety_settings = {
                        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
                        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
                        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
                        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
                    }
                    
                    model = genai.GenerativeModel('gemini-2.5-flash') # 혹은 'gemini-2.5-pro'

                    # 1단계: 이미지 속 재료 분석
                    prompt1 = "이 이미지에 있는 음식 재료들의 목록을 쉼표(,)로 구분해서 알려줘."
                    response1 = model.generate_content([prompt1, image], safety_settings=safety_settings)
                    ingredients = response1.text.strip()
                    
                    st.info(f"**✅ 분석된 재료:** {ingredients}")

                    # 2단계: 개인 정보와 재료를 바탕으로 레시피 추천 요청
                    bmi, bmi_category, bmr = calculate_health_metrics(gender, age, height, weight)
                    
                    prompt2 = f"""
                    당신은 최고의 개인 맞춤형 영양사이자 셰프입니다. 아래 사용자 정보와 식재료를 바탕으로, 건강 관리에 최적화된 맞춤형 요리 레시피와 조리법을 추천해 주세요.

                    ### 사용자 정보:
                    - **성별:** {gender}
                    - **나이:** {age}세
                    - **키:** {height}cm
                    - **몸무게:** {weight}kg
                    - **계산된 BMI:** {bmi} ({bmi_category})
                    - **추정 기초대사량(BMR):** 약 {bmr} kcal

                    ### 분석된 식재료:
                    - {ingredients}

                    ### 추천 가이드라인:
                    1.  **요리 이름:** 사용자의 흥미를 유발할 만한 건강한 요리 이름 1~2개를 제안해주세요.
                    2.  **선정 이유:** 이 요리가 왜 이 사용자({bmi_category} 상태)에게 좋은지, 영양학적 근거를 들어 간단히 설명해주세요.
                    3.  **조리법 (레시피):** 구체적인 단계별 조리법을 알려주세요. 건강을 위해 튀기기보다 굽거나 찌는 방식, 저염/저당 팁을 꼭 포함해주세요.
                    4.  **예상 영양 정보:** 완성된 1인분 요리의 예상 칼로리와 주요 영양소(탄수화물, 단백질, 지방)를 간략하게 알려주세요.
                    5.  **추가 팁:** 이 식재료로 만들 수 있는 다른 건강 요리 아이디어도 추가로 제안해주세요.
                    
                    **중요: 응답에는 절대 ''와 같은 이미지 관련 텍스트 태그를 포함하지 마세요.**
                    """
                    
                    response2 = model.generate_content(prompt2, safety_settings=safety_settings)

                    # 최종 결과 출력
                    st.subheader("🧑‍🍳 AI가 추천하는 당신만을 위한 레시피")
                    st.markdown(response2.text)

                except Exception as e:
                    st.error(f"분석 중 오류가 발생했습니다: {e}")