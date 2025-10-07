import streamlit as st

st.title("Body Mass Index (BMI) Calculator")

# Create two columns for input options
col1, col2 = st.columns(2)

with col1:
    height_unit = st.radio("Height Unit", ["Feet/Inches", "Meters"])
    
with col2:
    weight_unit = st.radio("Weight Unit", ["Pounds", "Kilograms"])

# Height input based on selected unit
if height_unit == "Feet/Inches":
    col1, col2 = st.columns(2)
    with col1:
        feet = st.number_input("Feet", min_value=0, max_value=10, value=5)
    with col2:
        inches = st.number_input("Inches", min_value=0.0, max_value=11.9, value=6.0, step=0.1)
    # Convert to meters for calculation
    height_m = (feet * 12 + inches) * 0.0254
else:
    height_m = st.number_input("Height (meters)", min_value=0.3, max_value=3.0, value=1.7, step=0.01)

# Weight input based on selected unit  
if weight_unit == "Pounds":
    weight_lbs = st.number_input("Weight (lbs)", min_value=1.0, max_value=1000.0, value=150.0, step=0.1)
    # Convert to kg for calculation
    weight_kg = weight_lbs * 0.453592
else:
    weight_kg = st.number_input("Weight (kg)", min_value=1.0, max_value=500.0, value=70.0, step=0.1)

# Calculate BMI button
if st.button("Calculate BMI", type="primary"):
    if height_m > 0:
        bmi = weight_kg / (height_m ** 2)
        
        # Display results
        st.markdown("---")
        st.subheader("Results")
        
        # Display BMI with color coding
        if bmi < 18.5:
            st.warning(f"**BMI: {bmi:.2f}** - Underweight")
        elif 18.5 <= bmi < 25:
            st.success(f"**BMI: {bmi:.2f}** - Normal weight")
        elif 25 <= bmi < 30:
            st.warning(f"**BMI: {bmi:.2f}** - Overweight")
        else:
            st.error(f"**BMI: {bmi:.2f}** - Obese")
        
        # Show BMI categories for reference
        with st.expander("BMI Categories"):
            st.write("""
            - **Underweight:** BMI < 18.5
            - **Normal weight:** BMI 18.5-24.9
            - **Overweight:** BMI 25-29.9
            - **Obese:** BMI ≥ 30
            """)
    else:
        st.error("Please enter a valid height")