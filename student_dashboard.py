
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import sqlite3
import os
import io

st.set_page_config(
    page_title="Student Performance Analytics and Management System",
    layout="wide"
)

st.title("Student Performance Analytics and Management System")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "student_performance.db")

DATA_COLUMNS = [
    "Hours_Studied",
    "Attendance",
    "Parental_Involvement",
    "Access_to_Resources",
    "Extracurricular_Activities",
    "Sleep_Hours",
    "Previous_Scores",
    "Motivation_Level",
    "Internet_Access",
    "Tutoring_Sessions",
    "Family_Income",
    "Teacher_Quality",
    "School_Type",
    "Peer_Influence",
    "Physical_Activity",
    "Learning_Disabilities",
    "Parental_Education_Level",
    "Distance_from_Home",
    "Gender",
    "Exam_Score"
]

NUMERIC_COLUMNS = [
    "Hours_Studied",
    "Attendance",
    "Sleep_Hours",
    "Previous_Scores",
    "Tutoring_Sessions",
    "Exam_Score"
]


def load_dataset():

    csv_path = os.path.join(BASE_DIR, "StudentPerformanceFactors.csv")
    xlsx_path = os.path.join(BASE_DIR, "StudentPerformanceFactors.xlsx")

    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
    elif os.path.exists(xlsx_path):
        df = pd.read_excel(xlsx_path)
    else:
        return None

    df.columns = df.columns.str.strip()

    missing_columns = [
        col for col in DATA_COLUMNS if col not in df.columns
    ]

    if missing_columns:
        st.error("The dataset is missing these columns:")
        st.write(missing_columns)
        st.stop()

    return df[DATA_COLUMNS].copy()


def clean_dataset(df):

    clean_df = df.copy()

    for col in NUMERIC_COLUMNS:

        clean_df[col] = pd.to_numeric(
            clean_df[col],
            errors="coerce"
        )

        median_value = clean_df[col].median()

        if pd.isna(median_value):
            median_value = 0

        clean_df[col] = clean_df[col].fillna(median_value)

    for col in DATA_COLUMNS:

        if col not in NUMERIC_COLUMNS:

            mode_value = clean_df[col].mode()

            if len(mode_value) > 0:
                clean_df[col] = clean_df[col].fillna(mode_value[0])
            else:
                clean_df[col] = clean_df[col].fillna("Unknown")

    clean_df["Study_Efficiency"] = np.where(
        clean_df["Hours_Studied"] > 0,
        clean_df["Exam_Score"] / clean_df["Hours_Studied"],
        np.nan
    )

    clean_df["Performance_Category"] = np.select(
        [
            clean_df["Exam_Score"] >= 80,
            (clean_df["Exam_Score"] >= 60) &
            (clean_df["Exam_Score"] < 80),
            clean_df["Exam_Score"] < 60
        ],
        [
            "Excellent",
            "Good",
            "Needs Improvement"
        ],
        default="Needs Improvement"
    )

    return clean_df


def get_connection():

    return sqlite3.connect(DB_PATH)


def create_database(df):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student (

            Student_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            Age INTEGER,

            Hours_Studied REAL,
            Attendance REAL,
            Parental_Involvement TEXT,
            Access_to_Resources TEXT,
            Extracurricular_Activities TEXT,
            Sleep_Hours REAL,
            Previous_Scores REAL,
            Motivation_Level TEXT,
            Internet_Access TEXT,
            Tutoring_Sessions INTEGER,
            Family_Income TEXT,
            Teacher_Quality TEXT,
            School_Type TEXT,
            Peer_Influence TEXT,
            Physical_Activity REAL,
            Learning_Disabilities TEXT,
            Parental_Education_Level TEXT,
            Distance_from_Home TEXT,
            Gender TEXT,
            Exam_Score REAL
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM student")
    count = cursor.fetchone()[0]

    if count == 0:

        columns = ", ".join(
            [f'"{col}"' for col in DATA_COLUMNS]
        )

        placeholders = ", ".join(
            ["?"] * len(DATA_COLUMNS)
        )

        query = f"""
            INSERT INTO student ({columns})
            VALUES ({placeholders})
        """

        rows_df = df[DATA_COLUMNS].astype(object)
        rows_df = rows_df.where(pd.notnull(rows_df), None)

        cursor.executemany(
            query,
            rows_df.values.tolist()
        )

    conn.commit()
    conn.close()


def read_records():

    conn = get_connection()

    records = pd.read_sql_query(
        "SELECT * FROM student ORDER BY Student_ID",
        conn
    )

    conn.close()

    return records


def add_student(values):

    conn = get_connection()
    cursor = conn.cursor()

    columns = ", ".join(
        [f'"{col}"' for col in values.keys()]
    )

    placeholders = ", ".join(
        ["?"] * len(values)
    )

    query = f"""
        INSERT INTO student ({columns})
        VALUES ({placeholders})
    """

    cursor.execute(
        query,
        list(values.values())
    )

    new_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return new_id


def update_student(student_id, values):

    conn = get_connection()
    cursor = conn.cursor()

    set_values = ", ".join(
        [f'"{col}" = ?' for col in values.keys()]
    )

    query = f"""
        UPDATE student
        SET {set_values}
        WHERE Student_ID = ?
    """

    parameters = list(values.values())
    parameters.append(int(student_id))

    cursor.execute(query, parameters)

    conn.commit()
    conn.close()


def delete_student(student_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM student WHERE Student_ID = ?",
        (int(student_id),)
    )

    conn.commit()
    conn.close()


df = load_dataset()

if df is None:

    st.error(
        "StudentPerformanceFactors.csv (or .xlsx) was not found. "
        "Place the file in the same folder as student_dashboard.py."
    )

    st.stop()

missing_before = df.isnull().sum()

clean_df = clean_dataset(df)

missing_after = clean_df.isnull().sum()

create_database(clean_df)


st.sidebar.title("Menu")

page = st.sidebar.radio(
    "Select Module",
    [
        "NumPy and Pandas",
        "Data Exploration",
        "Database Operations"
    ]
)


if page == "NumPy and Pandas":

    st.header("A. NumPy and Pandas")

    st.subheader("1. First 10 Student Records")

    st.dataframe(df.head(10))

    st.subheader("2. Dataset Information")

    st.write("Number of Rows:", df.shape[0])
    st.write("Number of Columns:", df.shape[1])

    info_table = pd.DataFrame({
        "Column": df.columns,
        "Non-Null Count": df.count().values,
        "Missing Values": df.isnull().sum().values,
        "Data Type": df.dtypes.astype(str).values
    })

    st.dataframe(info_table)

    st.write(
        "Memory usage (MB):",
        round(df.memory_usage(deep=True).sum() / 1024 ** 2, 2)
    )

    st.subheader("3. Missing Values")

    missing_table = pd.DataFrame({
        "Column Name": missing_before.index,
        "Missing Before Cleaning": missing_before.values,
        "Missing After Cleaning": missing_after[missing_before.index].values
    })

    st.dataframe(missing_table)

    st.write(
        "Numeric missing values are replaced with the median. "
        "Categorical missing values are replaced with the mode."
    )

    st.subheader("4. NumPy Statistical Calculations")

    exam_scores = clean_df["Exam_Score"].to_numpy()
    study_hours = clean_df["Hours_Studied"].to_numpy()

    above_80 = np.sum(exam_scores > 80)

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Mean Exam Score",
        round(np.mean(exam_scores), 2)
    )

    col2.metric(
        "Median Exam Score",
        round(np.median(exam_scores), 2)
    )

    col3.metric(
        "Standard Deviation",
        round(np.std(exam_scores), 2)
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Minimum Study Hours",
        round(np.min(study_hours), 2)
    )

    col2.metric(
        "Maximum Study Hours",
        round(np.max(study_hours), 2)
    )

    col3.metric(
        "Students Scoring Above 80",
        int(above_80)
    )

    st.subheader("5. New Columns")

    st.write("Study_Efficiency = Exam_Score / Hours_Studied")

    st.write(
        "Performance_Category is created using the following conditions:"
    )

    st.write("- Excellent: Exam Score greater than or equal to 80")
    st.write("- Good: Exam Score between 60 and below 80")
    st.write("- Needs Improvement: Exam Score below 60")

    st.dataframe(
        clean_df[
            [
                "Hours_Studied",
                "Exam_Score",
                "Study_Efficiency",
                "Performance_Category"
            ]
        ].head(10)
    )


elif page == "Data Exploration":

    st.header("B. Data Exploration and Visualization")

    st.subheader("1. Overall Student Statistics")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Average Exam Score",
        round(clean_df["Exam_Score"].mean(), 2)
    )

    col2.metric(
        "Average Attendance",
        round(clean_df["Attendance"].mean(), 2)
    )

    col3.metric(
        "Average Study Hours",
        round(clean_df["Hours_Studied"].mean(), 2)
    )

    st.subheader("2. Filter Student Records")

    col1, col2 = st.columns(2)

    with col1:

        gender = st.selectbox(
            "Gender",
            ["All"] + sorted(
                clean_df["Gender"].astype(str).unique().tolist()
            )
        )

        parental = st.selectbox(
            "Parental Involvement",
            ["All"] + sorted(
                clean_df["Parental_Involvement"].astype(str).unique().tolist()
            )
        )

    with col2:

        resources = st.selectbox(
            "Access to Resources",
            ["All"] + sorted(
                clean_df["Access_to_Resources"].astype(str).unique().tolist()
            )
        )

        motivation = st.selectbox(
            "Motivation Level",
            ["All"] + sorted(
                clean_df["Motivation_Level"].astype(str).unique().tolist()
            )
        )

    filtered_df = clean_df.copy()

    if gender != "All":

        filtered_df = filtered_df[
            filtered_df["Gender"].astype(str) == gender
        ]

    if parental != "All":

        filtered_df = filtered_df[
            filtered_df["Parental_Involvement"].astype(str) == parental
        ]

    if resources != "All":

        filtered_df = filtered_df[
            filtered_df["Access_to_Resources"].astype(str) == resources
        ]

    if motivation != "All":

        filtered_df = filtered_df[
            filtered_df["Motivation_Level"].astype(str) == motivation
        ]

    st.write("Number of students after filtering:", len(filtered_df))

    if len(filtered_df) > 0:

        st.subheader("3. Average Exam Score Based on Gender")

        gender_scores = filtered_df.groupby(
            "Gender"
        )["Exam_Score"].mean()

        fig, ax = plt.subplots()

        gender_scores.plot(
            kind="bar",
            ax=ax
        )

        ax.set_xlabel("Gender")
        ax.set_ylabel("Average Exam Score")
        ax.set_title("Average Exam Score by Gender")

        st.pyplot(fig)
        plt.close(fig)

        st.subheader("4. Student Performance Categories")

        category_counts = filtered_df[
            "Performance_Category"
        ].value_counts().reindex(
            ["Excellent", "Good", "Needs Improvement"],
            fill_value=0
        )

        category_counts = category_counts[category_counts > 0]

        fig, ax = plt.subplots()

        ax.pie(
            category_counts,
            labels=category_counts.index,
            autopct="%1.1f%%"
        )

        ax.set_title("Performance Category Distribution")

        st.pyplot(fig)
        plt.close(fig)

        st.subheader("5. Distribution of Examination Scores")

        fig, ax = plt.subplots()

        ax.hist(
            filtered_df["Exam_Score"],
            bins=10,
            edgecolor="black"
        )

        ax.set_xlabel("Exam Score")
        ax.set_ylabel("Number of Students")
        ax.set_title("Exam Score Distribution")

        st.pyplot(fig)
        plt.close(fig)

        st.subheader("6. Study Hours vs Exam Scores")

        fig, ax = plt.subplots()

        ax.scatter(
            filtered_df["Hours_Studied"],
            filtered_df["Exam_Score"]
        )

        ax.set_xlabel("Hours Studied")
        ax.set_ylabel("Exam Score")
        ax.set_title("Relationship Between Study Hours and Exam Scores")

        st.pyplot(fig)
        plt.close(fig)

        st.subheader("7. Average Exam Score by Parental Involvement")

        comparison_table = filtered_df.groupby(
            "Parental_Involvement"
        )["Exam_Score"].mean().reset_index()

        comparison_table.columns = [
            "Parental Involvement",
            "Average Exam Score"
        ]

        comparison_table["Average Exam Score"] = (
            comparison_table["Average Exam Score"].round(2)
        )

        st.dataframe(comparison_table)

        st.subheader("8. Download Filtered Student Records")

        csv_file = filtered_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download CSV",
            data=csv_file,
            file_name="filtered_student_records.csv",
            mime="text/csv"
        )

    else:

        st.warning("No student records match the selected filters.")


elif page == "Database Operations":

    st.header("C. Database Programming and GUI")

    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))

    records = read_records()

    st.subheader("1. View Student Records")

    st.write("Total records in database:", len(records))

    st.dataframe(records)

    st.divider()

    operation = st.selectbox(
        "Select Database Operation",
        [
            "Create Student",
            "Update Student",
            "Delete Student",
            "Search Student"
        ]
    )

    if operation == "Create Student":

        st.subheader("2. Add New Student")

        with st.form("add_student_form"):

            gender = st.selectbox(
                "Gender",
                ["Male", "Female"]
            )

            age = st.number_input(
                "Age",
                min_value=1,
                max_value=100,
                value=18
            )

            hours = st.number_input(
                "Hours Studied",
                min_value=0.0,
                max_value=100.0,
                value=20.0
            )

            attendance = st.number_input(
                "Attendance",
                min_value=0.0,
                max_value=100.0,
                value=80.0
            )

            exam_score = st.number_input(
                "Exam Score",
                min_value=0.0,
                max_value=100.0,
                value=70.0
            )

            submitted = st.form_submit_button("Add Student")

            if submitted:

                new_student = {
                    "Age": int(age),
                    "Gender": gender,
                    "Hours_Studied": hours,
                    "Attendance": attendance,
                    "Exam_Score": exam_score,

                    "Parental_Involvement": "Medium",
                    "Access_to_Resources": "Medium",
                    "Extracurricular_Activities": "No",
                    "Sleep_Hours": 7,
                    "Previous_Scores": 70,
                    "Motivation_Level": "Medium",
                    "Internet_Access": "Yes",
                    "Tutoring_Sessions": 0,
                    "Family_Income": "Medium",
                    "Teacher_Quality": "Medium",
                    "School_Type": "Public",
                    "Peer_Influence": "Neutral",
                    "Physical_Activity": 3,
                    "Learning_Disabilities": "No",
                    "Parental_Education_Level": "High School",
                    "Distance_from_Home": "Near"
                }

                new_id = add_student(new_student)

                st.session_state["flash"] = (
                    f"Student record added successfully! "
                    f"The new Student ID is {new_id}."
                )

                st.rerun()

    elif operation == "Update Student":

        st.subheader("3. Update Student Details")

        if len(records) > 0:

            student_ids = records["Student_ID"].tolist()

            selected_id = st.selectbox(
                "Select Student ID",
                student_ids
            )

            student = records[
                records["Student_ID"] == selected_id
            ].iloc[0]

            with st.form(f"update_student_form_{selected_id}"):

                gender = st.selectbox(
                    "Gender",
                    ["Male", "Female"],
                    index=0 if student["Gender"] == "Male" else 1
                )

                age_value = student["Age"]

                age = st.number_input(
                    "Age",
                    min_value=1,
                    max_value=100,
                    value=int(age_value) if pd.notna(age_value) else 18
                )

                hours = st.number_input(
                    "Hours Studied",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(student["Hours_Studied"])
                )

                attendance = st.number_input(
                    "Attendance",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(student["Attendance"])
                )

                exam_score = st.number_input(
                    "Exam Score",
                    min_value=0.0,
                    max_value=101.0,
                    value=float(student["Exam_Score"])
                )

                submitted = st.form_submit_button("Update Student")

                if submitted:

                    updated_values = {
                        "Gender": gender,
                        "Age": int(age),
                        "Hours_Studied": hours,
                        "Attendance": attendance,
                        "Exam_Score": exam_score
                    }

                    update_student(
                        selected_id,
                        updated_values
                    )

                    st.session_state["flash"] = (
                        f"Student {selected_id} updated successfully!"
                    )

                    st.rerun()

        else:

            st.info("No student records available.")

    elif operation == "Delete Student":

        st.subheader("4. Delete Student Record")

        if len(records) > 0:

            student_ids = records["Student_ID"].tolist()

            selected_id = st.selectbox(
                "Select Student ID to Delete",
                student_ids
            )

            st.dataframe(
                records[records["Student_ID"] == selected_id]
            )

            confirm = st.checkbox(
                f"Yes, permanently delete student {selected_id}",
                key=f"confirm_delete_{selected_id}"
            )

            if st.button("Delete Student", disabled=not confirm):

                delete_student(selected_id)

                st.session_state["flash"] = (
                    f"Student {selected_id} deleted successfully!"
                )

                st.rerun()

        else:

            st.info("No student records available.")

    elif operation == "Search Student":

        st.subheader("5. Search Student Using Student ID")

        search_id = st.number_input(
            "Enter Student ID",
            min_value=1,
            step=1
        )

        if st.button("Search Student"):

            conn = get_connection()

            result = pd.read_sql_query(
                "SELECT * FROM student WHERE Student_ID = ?",
                conn,
                params=(int(search_id),)
            )

            conn.close()

            if len(result) > 0:

                st.success("Student record found!")

                st.dataframe(result)

            else:

                st.warning("No student found with this ID.")
