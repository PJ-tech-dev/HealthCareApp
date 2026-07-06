const mongoose = require('mongoose');
const Medicine = require('../models/medicine');

// Connect to MongoDB
mongoose.connect('mongodb://localhost:27017/healthcare_assistant', {
  useNewUrlParser: true,
  useUnifiedTopology: true
});

const medicineData = [
  {
    name: "Paracetamol",
    genericName: "Acetaminophen",
    type: "tablet",
    category: "Pain Relief",
    description: "Effective pain reliever and fever reducer for mild to moderate pain",
    dosage: "500mg-1000mg every 4-6 hours, maximum 4000mg per day",
    usage: "Take with or without food. Swallow whole with water.",
    sideEffects: "Rare: nausea, rash, liver damage with overdose",
    contraindications: "Severe liver disease, alcohol dependency",
    price: 25,
    manufacturer: "Generic Pharma",
    prescriptionRequired: false,
    symptoms: ["headache", "fever", "body pain", "toothache", "muscle pain"],
    activeIngredients: ["Paracetamol 500mg"],
    strength: "500mg",
    packSize: "10 tablets",
    expiryMonths: 36,
    storageInstructions: "Store below 25°C in dry place"
  },
  {
    name: "Ibuprofen",
    genericName: "Ibuprofen",
    type: "tablet",
    category: "Anti-inflammatory",
    description: "Non-steroidal anti-inflammatory drug for pain, fever, and inflammation",
    dosage: "200mg-400mg every 4-6 hours, maximum 1200mg per day",
    usage: "Take with food to reduce stomach irritation",
    sideEffects: "Stomach upset, heartburn, dizziness, increased bleeding risk",
    contraindications: "Stomach ulcers, kidney disease, heart disease, pregnancy (3rd trimester)",
    price: 35,
    manufacturer: "MediCare Ltd",
    prescriptionRequired: false,
    symptoms: ["headache", "fever", "inflammation", "arthritis", "muscle pain", "back pain"],
    activeIngredients: ["Ibuprofen 200mg"],
    strength: "200mg",
    packSize: "20 tablets",
    expiryMonths: 24,
    storageInstructions: "Store in cool, dry place below 25°C"
  },
  {
    name: "Amoxicillin",
    genericName: "Amoxicillin",
    type: "capsule",
    category: "Antibiotic",
    description: "Broad-spectrum antibiotic for bacterial infections",
    dosage: "250mg-500mg every 8 hours for 7-10 days",
    usage: "Take with or without food. Complete full course even if feeling better",
    sideEffects: "Nausea, diarrhea, stomach upset, allergic reactions",
    contraindications: "Penicillin allergy, severe kidney disease",
    price: 120,
    manufacturer: "BioPharm Inc",
    prescriptionRequired: true,
    symptoms: ["bacterial infection", "throat infection", "respiratory infection", "urinary tract infection"],
    activeIngredients: ["Amoxicillin 250mg"],
    strength: "250mg",
    packSize: "21 capsules",
    expiryMonths: 24,
    storageInstructions: "Store in refrigerator 2-8°C"
  },
  {
    name: "Cetirizine",
    genericName: "Cetirizine Hydrochloride",
    type: "tablet",
    category: "Antihistamine",
    description: "Antihistamine for allergies, hay fever, and skin reactions",
    dosage: "10mg once daily, preferably in the evening",
    usage: "Take with or without food. May cause drowsiness",
    sideEffects: "Drowsiness, dry mouth, fatigue, headache",
    contraindications: "Severe kidney disease, pregnancy (consult doctor)",
    price: 45,
    manufacturer: "AllerCare Pharma",
    prescriptionRequired: false,
    symptoms: ["allergy", "hay fever", "runny nose", "sneezing", "itching", "skin rash"],
    activeIngredients: ["Cetirizine Hydrochloride 10mg"],
    strength: "10mg",
    packSize: "10 tablets",
    expiryMonths: 36,
    storageInstructions: "Store below 30°C, protect from moisture"
  },
  {
    name: "Omeprazole",
    genericName: "Omeprazole",
    type: "capsule",
    category: "Acid Reducer",
    description: "Proton pump inhibitor for acid reflux, heartburn, and stomach ulcers",
    dosage: "20mg once daily before breakfast",
    usage: "Swallow whole, do not crush or chew. Take 30-60 minutes before eating",
    sideEffects: "Headache, nausea, diarrhea, stomach pain, gas",
    contraindications: "Liver disease, osteoporosis, low magnesium levels",
    price: 85,
    manufacturer: "GastroMed Ltd",
    prescriptionRequired: false,
    symptoms: ["acid reflux", "heartburn", "stomach pain", "indigestion", "gastritis"],
    activeIngredients: ["Omeprazole 20mg"],
    strength: "20mg",
    packSize: "14 capsules",
    expiryMonths: 24,
    storageInstructions: "Store below 25°C, protect from light and moisture"
  }
];

async function addMedicineData() {
  try {
    // Clear existing data
    await Medicine.deleteMany({});
    console.log('Cleared existing medicine data');

    // Add new data
    const result = await Medicine.insertMany(medicineData);
    console.log(`Added ${result.length} medicines to database`);
    
    // Display added medicines
    result.forEach(medicine => {
      console.log(`- ${medicine.name} (${medicine.category})`);
    });

  } catch (error) {
    console.error('Error adding medicine data:', error);
  } finally {
    mongoose.connection.close();
  }
}

addMedicineData();
