const mongoose = require('mongoose');
const Medicine = require('./models/medicine');

const medicinesData = [
  {
    keyword: 'fever',
    allopathy: 'Paracetamol, Ibuprofen',
    naturopathy: 'Ginger tea, Tulsi leaves'
  },
  {
    keyword: 'cough',
    allopathy: 'Dextromethorphan, Guaifenesin',
    naturopathy: 'Honey, Steam inhalation'
  },
  {
    keyword: 'headache',
    allopathy: 'Aspirin, Acetaminophen',
    naturopathy: 'Peppermint oil, Lavender oil'
  },
  {
    keyword: 'nausea',
    allopathy: 'Ondansetron, Metoclopramide',
    naturopathy: 'Ginger, Lemon water'
  },
  {
    keyword: 'rash',
    allopathy: 'Hydrocortisone cream, Antihistamines',
    naturopathy: 'Aloe vera, Oatmeal baths'
  },
  {
    keyword: 'joint pain',
    allopathy: 'NSAIDs, Corticosteroids',
    naturopathy: 'Turmeric, Epsom salt baths'
  },
  {
    keyword: 'fatigue',
    allopathy: 'Iron supplements, Vitamin B12',
    naturopathy: 'Balanced diet, Adequate sleep'
  },
  {
    keyword: 'anxiety',
    allopathy: 'Benzodiazepines, SSRIs',
    naturopathy: 'Meditation, Chamomile tea'
  },
  {
    keyword: 'depression',
    allopathy: 'SSRIs, SNRIs',
    naturopathy: 'Exercise, St. John\'s Wort'
  },
  {
    keyword: 'high blood pressure',
    allopathy: 'ACE inhibitors, Beta blockers',
    naturopathy: 'Garlic, DASH diet'
  },
  {
    keyword: 'diabetes',
    allopathy: 'Metformin, Insulin therapy',
    naturopathy: 'Cinnamon, Fenugreek seeds'
  },
  {
    keyword: 'asthma',
    allopathy: 'Inhaled corticosteroids, Bronchodilators',
    naturopathy: 'Eucalyptus oil, Breathing exercises'
  },
  {
    keyword: 'allergies',
    allopathy: 'Antihistamines, Nasal corticosteroids',
    naturopathy: 'Local honey, Quercetin supplements'
  },
  {
    keyword: 'migraine',
    allopathy: 'Triptans, NSAIDs',
    naturopathy: 'Magnesium, Riboflavin supplements'
  },
  {
    keyword: 'obesity',
    allopathy: 'Orlistat, Phentermine',
    naturopathy: 'Green tea, Regular exercise'
  }
];

async function seedMedicines() {
  try {
    await mongoose.connect('mongodb://localhost:27017/healthcare');
    console.log('Connected to MongoDB');

    await Medicine.deleteMany({});
    console.log('Cleared existing medicines');

    await Medicine.insertMany(medicinesData);
    console.log('Inserted medicine seed data');

    await mongoose.disconnect();
    console.log('Disconnected from MongoDB');
  } catch (error) {
    console.error('Error seeding medicines:', error);
  }
}

seedMedicines();
