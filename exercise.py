import streamlit as st
import requests
import datetime
import google.generativeai as genai
import os
import pandas as pd
# .env 파일을 읽어오기 위한 라이브러리 임포트
from dotenv import load_dotenv
# GPS 좌표를 가져오기 위한 커스텀 컴포넌트를 임포트합니다.
from streamlit_geolocation import streamlit_geolocation

# 스크립트 시작 시 .env 파일의 내용을 환경 변수로 로드합니다.
load_dotenv()

# -------------------------------------------------------------------
# OpenWeatherMap API를 이용해 날씨 정보를 가져오는 함수
# -------------------------------------------------------------------
def get_weather(lat, lon, api_key):
    """주어진 좌표의 현재 날씨 정보를 가져옵니다."""
    base_url = "http://api.openweathermap.org/data/2.5/weather?"
    complete_url = f"{base_url}lat={lat}&lon={lon}&appid={api_key}&lang=kr&units=metric"
    response = requests.get(complete_url)
    weather_data = response.json()
    
    if weather_data.get("cod") == 200:
        main_info = weather_data["main"]
        weather_description_info = weather_data["weather"][0]
        return {
            "temperature": main_info["temp"], "feels_like": main_info["feels_like"],
            "humidity": main_info["humidity"], "description": weather_description_info["description"],
            "icon": weather_description_info["icon"], "city": weather_data["name"]
        }
    return None

# -------------------------------------------------------------------
# Gemini API를 이용해 운동을 추천하는 함수
# -------------------------------------------------------------------
def get_exercise_recommendation(weather_info):
    """날씨 정보에 기반하여 Gemini API를 통해 운동 추천을 생성합니다."""
    try:
        # os.environ.get()을 사용하여 환경 변수에서 키를 가져옵니다.
        gemini_api_key = os.environ.get("GEMINI_API_KEY")
        genai.configure(api_key=gemini_api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""
        현재 '{weather_info['city']}'의 날씨는 '{weather_info['description']}'이며, 온도는 {weather_info['temperature']:.1f}°C, 체감 온도는 {weather_info['feels_like']:.1f}°C입니다.
        이러한 날씨에 딱 맞는 운동 3가지를 추천해주세요.

        답변은 아래 형식에 맞춰서 한국어로, 마크다운 형식으로 정리해주세요:

        ### AI 운동 추천
        ---
        1. **운동 이름:** (예: 공원 조깅)
           - **추천 이유:** (왜 이 날씨에 이 운동이 좋은지 1~2문장으로 설명)
           - **팁:** (운동 시 참고할 만한 간단한 팁)
        2. **운동 이름:** ...
        3. **운동 이름:** ...
        """
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        st.error(f"Gemini API 호출 중 오류가 발생했습니다: {e}")
        return "추천을 생성하는 데 실패했습니다. API 키 설정을 확인해주세요."

# -------------------------------------------------------------------
# Streamlit 앱 UI 구성
# -------------------------------------------------------------------
st.set_page_config(page_title="스마트 운동 추천 앱")
st.title("GPS 기반 스마트 운동 추천")
st.write("아래 버튼을 눌러 현재 위치의 날씨를 확인하고 운동 정보를 추천받으세요.")

location_data = streamlit_geolocation()

# --- API 키 로드 ---
openweather_api_key = os.environ.get("OPENWEATHER_API_KEY")
gemini_api_key = os.environ.get("GEMINI_API_KEY")

if location_data and location_data.get('latitude') is not None and location_data.get('longitude') is not None:
    lat, lon = location_data['latitude'], location_data['longitude']

    st.info(f"현재 위치를 확인했습니다. (위도: {lat:.4f}, 경도: {lon:.4f})")

    # 간단한 지도로 현재 위치 표시
    map_data = pd.DataFrame({'lat': [lat], 'lon': [lon]})
    st.map(map_data, zoom=15)

    st.markdown("---")
    
    if not openweather_api_key or not gemini_api_key:
        st.error("API 키가 설정되지 않았습니다. .env 파일을 확인하세요.")
    else:
        with st.spinner("날씨 정보 확인 및 운동 추천 생성 중..."):
            weather_info = get_weather(lat, lon, openweather_api_key)
            
            if weather_info:
                st.success(f"'{weather_info['city']}'의 날씨를 확인했습니다!")
                
                # 날씨 정보 UI
                st.subheader("현재 날씨")
                icon_url = f"http://openweathermap.org/img/wn/{weather_info['icon']}@2x.png"
                col1, col2 = st.columns([0.3, 0.7])
                with col1:
                    st.image(icon_url, width=80)
                with col2:
                    st.metric("날씨", weather_info['description'].capitalize())
                    st.metric("현재 온도", f"{weather_info['temperature']:.1f}°C", f"체감: {weather_info['feels_like']:.1f}°C")

                st.markdown("---")

                # 운동 추천 UI
                recommendation = get_exercise_recommendation(weather_info)
                st.markdown(recommendation)
            else:
                st.error("날씨 정보를 가져오는 데 실패했습니다.")
else:
    st.info("버튼을 클릭하여 위치 정보 사용에 동의해주세요.")

# --- 디버깅 정보 표시 섹션 ---
with st.expander("디버깅 정보"):
    st.write("**환경 변수 API 키 확인:**")
    if gemini_api_key:
        st.success("GEMINI_API_KEY: 설정됨")
    else:
        st.error("GEMINI_API_KEY: 설정되지 않음")

    if openweather_api_key:
        st.success("OPENWEATHER_API_KEY: 설정됨")
    else:
        st.error("OPENWEATHER_API_KEY: 설정되지 않음")
    
    st.caption("만약 키가 '설정되지 않음'으로 나온다면, .env 파일이 올바르게 설정되었는지 확인하세요.")
