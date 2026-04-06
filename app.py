import streamlit as st
import hashlib
import json
import time
import csv
import pandas as pd
import os

# --- Backend: Blockchain Logic ---
class MedicalRecordBlock:
    def __init__(self, index, patient_name, diagnosis, doctor_name, previous_hash):
        self.index = index
        self.timestamp = time.time()
        self.patient_name = patient_name
        self.diagnosis = diagnosis
        self.doctor_name = doctor_name
        self.previous_hash = previous_hash
        self.authorized_entities = [] 
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        block_data = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "patient": self.patient_name,
            "diagnosis": self.diagnosis,
            "doctor": self.doctor_name,
            "previous_hash": self.previous_hash
        }, sort_keys=True).encode()
        return hashlib.sha256(block_data).hexdigest()

    def grant_access(self, entity_name):
        if entity_name not in self.authorized_entities:
            self.authorized_entities.append(entity_name)
        return True

    def read_data(self, requesting_entity):
        if requesting_entity in self.authorized_entities:
            return {
                "status": "authorized",
                "data": f"Patient: {self.patient_name}\n\nDiagnosis: {self.diagnosis}\n\nDoctor: {self.doctor_name}"
            }
        else:
            return {
                "status": "denied",
                "data": f"Access Denied for {requesting_entity}!\n\nEncrypted Hash: {self.hash}"
            }

class EHR_Blockchain:
    def __init__(self):
        self.chain = [self.create_genesis_block()]

    def create_genesis_block(self):
        return MedicalRecordBlock(0, "System Initialization", "None", "None", "0")

    def get_latest_block(self):
        return self.chain[-1]

    def add_patient_record(self, patient_name, diagnosis, doctor_name):
        previous_block_hash = self.get_latest_block().hash
        new_block = MedicalRecordBlock(len(self.chain), patient_name, diagnosis, doctor_name, previous_block_hash)
        self.chain.append(new_block)
        save_status = self.save_to_excel()
        return new_block, save_status

    def save_to_excel(self):
        try:
            with open('patients_records.csv', mode='w', newline='', encoding='utf-8-sig') as file:
                writer = csv.writer(file)
                writer.writerow(['Record ID', 'Patient Name', 'Diagnosis', 'Doctor Name', 'Secret Hash'])
                for block in self.chain:
                    if block.index == 0:
                        continue
                    writer.writerow([block.index, block.patient_name, block.diagnosis, block.doctor_name, block.hash])
            return True
        except PermissionError:
            return False

# --- Frontend: Streamlit Interface ---
st.set_page_config(page_title="Blockchain EHR App", layout="centered")

if 'health_chain' not in st.session_state:
    st.session_state.health_chain = EHR_Blockchain()

st.title("Blockchain EHR Web App")
st.markdown("---")

tab1, tab2, tab3, tab4 = st.tabs(["Add Record", "Read Data", "Patient Dashboard", "View Excel Database"])

# --- TAB 1: Add Record ---
with tab1:
    st.header("Add New Medical Record")
    patient_input = st.text_input("Patient Name", key="add_patient")
    diagnosis_input = st.text_area("Diagnosis / Prescription", key="add_diag")
    doctor_input = st.text_input("Doctor Name", key="add_doc")
    
    if st.button("Encrypt and Add to Blockchain"):
        if patient_input and diagnosis_input and doctor_input:
            new_block, is_saved = st.session_state.health_chain.add_patient_record(patient_input, diagnosis_input, doctor_input)
            if is_saved:
                st.success("Record encrypted and exported to Excel successfully!")
            else:
                st.error("Error: Excel file is open. Record added to blockchain but Excel update failed.")
            st.info(f"Block Hash: {new_block.hash}")
        else:
            st.error("Please fill all fields.")

# --- TAB 2: Read Data ---
with tab2:
    st.header("Medical Entity Access")
    read_entity_name = st.text_input("Enter your entity name", key="read_entity")
    
    if st.button("Search and Read Record"):
        # This will search all blocks for authorized access for this entity
        found_any = False
        for block in st.session_state.health_chain.chain:
            if block.index == 0: continue
            result = block.read_data(read_entity_name)
            if result["status"] == "authorized":
                st.success(f"Record Found (ID: {block.index})\n\n{result['data']}")
                found_any = True
        
        if not found_any:
            st.error("No authorized records found for this entity name.")

# --- TAB 3: Patient Dashboard ---
with tab3:
    st.header("Patient Control Dashboard")
    grant_entity_name = st.text_input("Entity name to authorize", key="grant_entity")
    
    if st.button("Grant Access to All My Records"):
        if grant_entity_name:
            if len(st.session_state.health_chain.chain) > 1:
                for block in st.session_state.health_chain.chain:
                    if block.index == 0: continue
                    block.grant_access(grant_entity_name)
                st.success(f"Access granted to {grant_entity_name} for all existing records.")
            else:
                st.warning("No records found to authorize.")
        else:
            st.error("Please enter an entity name.")

# --- TAB 4: View Database ---
with tab4:
    st.header("Database Monitor (Excel/CSV)")
    if os.path.exists('patients_records.csv'):
        df = pd.read_csv('patients_records.csv')
        st.dataframe(df, use_container_width=True)
        with open("patients_records.csv", "rb") as file:
            st.download_button(label="Download Excel File", data=file, file_name="patients_records.csv", mime="text/csv")
    else:
        st.info("No records exported yet.")