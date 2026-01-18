# app.py
import streamlit as st
import os
import sys
import json
from jssp.ir import IR, validate_ir_json
from utils.parser import parse_jobs_first_to_ir_base
from utils.model_loader import load_model
from utils.solver import solve_jssp
from utils.visualization import plot_gantt, get_stats

# Setup project root
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.append(PROJECT_ROOT)

st.title("JSSP Solver Demo - Job Shop Scheduling với LLM")
st.markdown("Nhập mô tả bài toán bằng tiếng Việt hoặc tiếng Anh. Hệ thống sẽ phân tích, dùng LLM hoàn thiện và giải lịch trình.")

user_input = st.text_area(
    "Mô tả bài toán (ví dụ jobs, operations, ràng buộc)",
    height=350,
    value="""Tôi có 13 jobs sau:
J0: M0:3 M1:2 M2:2
J1: M0:2 M2:1 M1:4
J2: M1:4 M2:3 M0:2
J3:  M0:3  M1:5  M2:2  M3:4  M4:6  M5:3  M6:5  M7:2  M8:4  M9:6  M10:3  M11:5  M12:4  M13:2  M14:6
... (các job còn lại như trong notebook)
ưu tiên job ngắn trước để giảm makespan
C: max=200 ; lock=J0O1>J1O1"""
)

if st.button("Giải bài toán"):
    with st.spinner("Đang phân tích input..."):
        ir_base = parse_jobs_first_to_ir_base(user_input)
    
    with st.spinner("Tải mô hình LLM..."):
        model, tokenizer = load_model()
    
    with st.spinner("Hoàn thiện IR bằng LLM..."):
        # Hàm complete_ir_with_llm (đưa vào utils nếu muốn tách thêm)
        prompt = f"Hoàn thiện JSON IR cho bài toán JSSP sau:\n{json.dumps(ir_base, indent=2)}\nChỉ trả về JSON hợp lệ."
        inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
        outputs = model.generate(**inputs, max_new_tokens=1024)
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        json_match = re.search(r"\{.*\}", response, re.DOTALL)
        if json_match:
            try:
                full_ir_dict = json.loads(json_match.group(0))
                valid, ir, err = validate_ir_json(json.dumps(full_ir_dict))
                if valid:
                    st.success("IR đã được tạo thành công!")
                else:
                    st.error(f"Lỗi validate IR: {err}")
                    ir = None
            except:
                st.error("Không parse được JSON từ LLM")
                ir = None
        else:
            st.error("LLM không trả về JSON hợp lệ")
            ir = None
    
    if ir:
        with st.spinner("Đang giải lịch trình..."):
            schedule, makespan = solve_jssp(ir)
            if schedule:
                st.success(f"Makespan tối ưu: **{makespan}**")
                
                st.subheader("Lịch trình chi tiết")
                st.json(schedule)
                
                st.subheader("Biểu đồ Gantt")
                fig = plot_gantt(schedule, ir, makespan)
                st.pyplot(fig)
                
                st.subheader("Thống kê")
                stats = get_stats(schedule, makespan, ir)
                st.json(stats)
            else:
                st.error("Không tìm thấy lời giải tối ưu.")