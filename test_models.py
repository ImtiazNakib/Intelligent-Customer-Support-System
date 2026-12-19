
import joblib

# Load the three selected SVM models
type_model = joblib.load("models/type_svm.pkl")
priority_model = joblib.load("models/priority_svm.pkl")
department_model = joblib.load("models/queue_svm.pkl")

# Example customer support ticket
subject = "Laptop not working"
body = "My laptop stopped working yesterday. Please help me fix it."

text = subject + " " + body

# Predict ticket information
ticket_type = type_model.predict([text])[0]
priority = priority_model.predict([text])[0]
department = department_model.predict([text])[0]

# Display predictions
print("\n===== CUSTOMER SUPPORT ANALYSIS =====")
print("Customer Message:", text)
print("Ticket Type:", ticket_type)
print("Priority:", priority)
print("Department:", department)
print("====================================")
