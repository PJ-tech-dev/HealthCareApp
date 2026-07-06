const mongoose = require('mongoose');
const Medicine = require('../models/medicine');
require('dotenv').config();

const sampleMedicines = [
  {
    name: 'Paracetamol',
    genericName: 'Acetaminophen',
    type: 'tablet',
    category: 'Analgesic',
    description: 'Pain reliever and fever reducer',
    dosage: '500mg every 4-6 hours',
    usage: 'For pain relief and fever reduction',
    sideEffects: 'Rare: nausea, skin rash',
    contraindications: 'Severe liver disease',
    price: 25,
    manufacturer: 'Generic Pharma',
    prescriptionRequired: false,
    symptoms: ['headache', 'fever', 'body pain', 'toothache'],
    activeIngredients: ['Paracetamol 500mg'],
    strength: '500mg',
    packSize: '10 tablets'
  },
  {
    name: 'Ibuprofen',
    genericName: 'Ibuprofen',
    type: 'tablet',
    category: 'Anti-inflammatory',
    description: 'Non-steroidal anti-inflammatory drug (NSAID)',
    dosage: '400mg every 6-8 hours',
    usage: 'For pain, inflammation, and fever',
    sideEffects: 'Stomach upset, dizziness',
    contraindications: 'Stomach ulcers, kidney disease',
    price: 35,
    manufacturer: 'MediCorp',
    prescriptionRequired: false,
    symptoms: ['inflammation', 'joint pain', 'muscle pain', 'fever'],
    activeIngredients: ['Ibuprofen 400mg'],
    strength: '400mg',
    packSize: '20 tablets'
  },
  {
    name: 'Amoxicillin',
    genericName: 'Amoxicillin',
    type: 'capsule',
    category: 'Antibiotic',
    description: 'Broad-spectrum antibiotic',
    dosage: '500mg three times daily',
    usage: 'For bacterial infections',
    sideEffects: 'Nausea, diarrhea, allergic reactions',
    contraindications: 'Penicillin allergy',
    price: 120,
    manufacturer: 'AntiBio Labs',
    prescriptionRequired: true,
    symptoms: ['bacterial infection', 'respiratory infection', 'urinary tract infection'],
    activeIngredients: ['Amoxicillin 500mg'],
    strength: '500mg',
    packSize: '21 capsules'
  },
  {
    name: 'Cetirizine',
    genericName: 'Cetirizine Hydrochloride',
    type: 'tablet',
    category: 'Antihistamine',
    description: 'Allergy relief medication',
    dosage: '10mg once daily',
    usage: 'For allergic reactions and hay fever',
    sideEffects: 'Drowsiness, dry mouth',
    contraindications: 'Severe kidney disease',
    price: 45,
    manufacturer: 'AllergyFree Inc',
    prescriptionRequired: false,
    symptoms: ['allergy', 'hay fever', 'skin rash', 'itching'],
    activeIngredients: ['Cetirizine Hydrochloride 10mg'],
    strength: '10mg',
    packSize: '10 tablets'
  },
  {
    name: 'Omeprazole',
    genericName: 'Omeprazole',
    type: 'capsule',
    category: 'Proton Pump Inhibitor',
    description: 'Reduces stomach acid production',
    dosage: '20mg once daily before meals',
    usage: 'For acid reflux, heartburn, and ulcers',
    sideEffects: 'Headache, nausea, diarrhea',
    contraindications: 'Hypersensitivity to omeprazole',
    price: 85,
    manufacturer: 'GastroMed',
    prescriptionRequired: false,
    symptoms: ['acid reflux', 'heartburn', 'stomach ulcer', 'indigestion'],
    activeIngredients: ['Omeprazole 20mg'],
    strength: '20mg',
    packSize: '14 capsules'
  },
  {
    name: 'Loratadine',
    genericName: 'Loratadine',
    type: 'tablet',
    category: 'Antihistamine',
    description: 'Non-drowsy allergy relief',
    dosage: '10mg once daily',
    usage: 'For seasonal allergies and hives',
    sideEffects: 'Headache, fatigue',
    contraindications: 'Severe liver disease',
    price: 55,
    manufacturer: 'ClearAir Pharma',
    prescriptionRequired: false,
    symptoms: ['seasonal allergy', 'runny nose', 'sneezing', 'hives'],
    activeIngredients: ['Loratadine 10mg'],
    strength: '10mg',
    packSize: '30 tablets'
  },
  {
    name: 'Aspirin',
    genericName: 'Acetylsalicylic Acid',
    type: 'tablet',
    category: 'Analgesic',
    description: 'Pain reliever and blood thinner',
    dosage: '325mg every 4 hours',
    usage: 'For pain relief and cardiovascular protection',
    sideEffects: 'Stomach irritation, bleeding risk',
    contraindications: 'Bleeding disorders, children under 16',
    price: 20,
    manufacturer: 'CardioSafe',
    prescriptionRequired: false,
    symptoms: ['headache', 'muscle pain', 'inflammation'],
    activeIngredients: ['Acetylsalicylic Acid 325mg'],
    strength: '325mg',
    packSize: '100 tablets'
  },
  {
    name: 'Dextromethorphan',
    genericName: 'Dextromethorphan HBr',
    type: 'syrup',
    category: 'Cough Suppressant',
    description: 'Cough suppressant for dry cough',
    dosage: '15ml every 4 hours',
    usage: 'For dry, non-productive cough',
    sideEffects: 'Drowsiness, dizziness',
    contraindications: 'MAO inhibitor use',
    price: 65,
    manufacturer: 'CoughCare',
    prescriptionRequired: false,
    symptoms: ['dry cough', 'persistent cough'],
    activeIngredients: ['Dextromethorphan HBr 15mg/5ml'],
    strength: '15mg/5ml',
    packSize: '100ml bottle'
  },
  {
    name: 'Diphenhydramine',
    genericName: 'Diphenhydramine HCl',
    type: 'tablet',
    category: 'Antihistamine',
    description: 'Allergy relief and sleep aid',
    dosage: '25mg every 6 hours',
    usage: 'For allergies, motion sickness, and sleep',
    sideEffects: 'Drowsiness, dry mouth, blurred vision',
    contraindications: 'Glaucoma, enlarged prostate',
    price: 40,
    manufacturer: 'SleepWell Pharma',
    prescriptionRequired: false,
    symptoms: ['allergy', 'insomnia', 'motion sickness', 'itching'],
    activeIngredients: ['Diphenhydramine HCl 25mg'],
    strength: '25mg',
    packSize: '24 tablets'
  },
  {
    name: 'Metformin',
    genericName: 'Metformin Hydrochloride',
    type: 'tablet',
    category: 'Antidiabetic',
    description: 'Blood sugar control medication',
    dosage: '500mg twice daily with meals',
    usage: 'For type 2 diabetes management',
    sideEffects: 'Nausea, diarrhea, metallic taste',
    contraindications: 'Kidney disease, heart failure',
    price: 95,
    manufacturer: 'DiabetCare',
    prescriptionRequired: true,
    symptoms: ['diabetes', 'high blood sugar'],
    activeIngredients: ['Metformin Hydrochloride 500mg'],
    strength: '500mg',
    packSize: '60 tablets'
  }
];

async function seedMedicines() {
  try {
    // Connect to MongoDB
    await mongoose.connect(process.env.MONGODB_URI || 'mongodb://localhost:27017/healthapp');
    console.log('Connected to MongoDB');

    // Clear existing medicines
    await Medicine.deleteMany({});
    console.log('Cleared existing medicines');

    // Insert sample medicines
    const insertedMedicines = await Medicine.insertMany(sampleMedicines);
    console.log(`Inserted ${insertedMedicines.length} medicines`);

    console.log('Sample medicines added successfully!');
    process.exit(0);
  } catch (error) {
    console.error('Error seeding medicines:', error);
    process.exit(1);
  }
}

seedMedicines();
