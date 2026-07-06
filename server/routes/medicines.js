const express = require('express');
const Medicine = require('../models/medicine');
const authMiddleware = require('../middleware/auth');
const adminMiddleware = require('../middleware/admin');
const axios = require('axios');

const router = express.Router();

// Get all medicines with search functionality
router.get('/', async (req, res) => {
  try {
    const { search, category, type, limit = 50 } = req.query;
    let query = {};

    // Text search across multiple fields
    if (search) {
      query.$or = [
        { name: { $regex: search, $options: 'i' } },
        { genericName: { $regex: search, $options: 'i' } },
        { description: { $regex: search, $options: 'i' } },
        { symptoms: { $in: [new RegExp(search, 'i')] } },
        { category: { $regex: search, $options: 'i' } }
      ];
    }

    // Filter by category
    if (category) {
      query.category = { $regex: category, $options: 'i' };
    }

    // Filter by type
    if (type) {
      query.type = type;
    }

    const medicines = await Medicine.find(query)
      .limit(parseInt(limit))
      .sort({ name: 1 });

    res.json(medicines);
  } catch (error) {
    console.error('Error fetching medicines:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Search medicines by symptoms
router.get('/search/symptoms', async (req, res) => {
  try {
    const { symptoms } = req.query;
    if (!symptoms) {
      return res.status(400).json({ message: 'Symptoms parameter required' });
    }

    const symptomArray = symptoms.split(',').map(s => s.trim());
    const medicines = await Medicine.find({
      symptoms: { $in: symptomArray.map(s => new RegExp(s, 'i')) }
    }).limit(20);

    res.json(medicines);
  } catch (error) {
    console.error('Error searching by symptoms:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Get medicine by ID
router.get('/:id', async (req, res) => {
  try {
    const medicine = await Medicine.findById(req.params.id);
    if (!medicine) {
      return res.status(404).json({ message: 'Medicine not found' });
    }
    res.json(medicine);
  } catch (error) {
    console.error('Error fetching medicine:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Add medicine (admin only)
router.post('/', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const medicine = new Medicine(req.body);
    await medicine.save();
    res.status(201).json(medicine);
  } catch (error) {
    console.error('Error creating medicine:', error);
    res.status(400).json({ message: 'Error creating medicine', error: error.message });
  }
});

// Update medicine (admin only)
router.put('/:id', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const medicine = await Medicine.findByIdAndUpdate(
      req.params.id,
      req.body,
      { new: true, runValidators: true }
    );
    if (!medicine) {
      return res.status(404).json({ message: 'Medicine not found' });
    }
    res.json(medicine);
  } catch (error) {
    console.error('Error updating medicine:', error);
    res.status(400).json({ message: 'Error updating medicine', error: error.message });
  }
});

// Delete medicine (admin only)
router.delete('/:id', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const medicine = await Medicine.findByIdAndDelete(req.params.id);
    if (!medicine) {
      return res.status(404).json({ message: 'Medicine not found' });
    }
    res.json({ message: 'Medicine deleted successfully' });
  } catch (error) {
    console.error('Error deleting medicine:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Enhanced medicine recommendations with web search
router.post('/recommend', async (req, res) => {
  try {
    const { symptoms, userProfile } = req.body;

    if (!symptoms || symptoms.trim() === '') {
      return res.status(400).json({ message: 'Symptoms are required' });
    }

    console.log('Enhanced medicine recommendation request:', { symptoms, userProfile });

    // Step 1: Search local database for medicines
    const symptomsArray = symptoms.trim().split(',').map(s => s.trim());
    const localQuery = {
      $or: [
        { symptoms: { $in: symptomsArray.map(s => new RegExp(s, 'i')) } },
        { name: { $regex: symptoms, $options: 'i' } },
        { description: { $regex: symptoms, $options: 'i' } }
      ]
    };

    const localMedicines = await Medicine.find(localQuery).limit(10);

    // Step 2: Enhance with web search information
    const enhancedMedicines = await Promise.all(
      localMedicines.map(async (medicine) => {
        try {
          // Search for additional information about the medicine
          const webInfo = await searchMedicineInfo(medicine.name, symptoms);
          return {
            ...medicine.toObject(),
            webInfo,
            relevanceScore: calculateRelevanceScore(medicine, symptomsArray),
            personalizedNote: generatePersonalizedNote(medicine, userProfile),
            safetyWarning: generateSafetyWarning(medicine, userProfile)
          };
        } catch (error) {
          console.error(`Error enhancing medicine ${medicine.name}:`, error);
          return {
            ...medicine.toObject(),
            webInfo: null,
            relevanceScore: calculateRelevanceScore(medicine, symptomsArray),
            personalizedNote: generatePersonalizedNote(medicine, userProfile),
            safetyWarning: generateSafetyWarning(medicine, userProfile)
          };
        }
      })
    );

    // Step 3: Sort by relevance score
    enhancedMedicines.sort((a, b) => b.relevanceScore - a.relevanceScore);

    // Step 4: Add general symptom information from web search
    const symptomInfo = await searchSymptomInfo(symptoms);

    res.json({
      medicines: enhancedMedicines,
      symptomInfo,
      searchQuery: symptoms,
      totalResults: enhancedMedicines.length,
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('Error in enhanced medicine recommendation:', error);
    res.status(500).json({ message: 'Server error', error: error.message });
  }
});

// Helper function to search for medicine information
async function searchMedicineInfo(medicineName, symptoms) {
  try {
    // This is a placeholder for web search functionality
    // In a real implementation, you would use Google Custom Search API or similar
    const searchQuery = `${medicineName} medicine for ${symptoms} uses side effects`;

    // For now, return structured information based on the medicine name
    return {
      searchQuery,
      additionalUses: await getAdditionalUses(medicineName),
      interactions: await getDrugInteractions(medicineName),
      alternatives: await getAlternativeMedicines(medicineName),
      webSources: [
        `https://www.drugs.com/search.php?searchterm=${encodeURIComponent(medicineName)}`,
        `https://www.webmd.com/search/search_results/default.aspx?query=${encodeURIComponent(medicineName)}`,
        `https://medlineplus.gov/druginfo/meds/search.html?query=${encodeURIComponent(medicineName)}`
      ]
    };
  } catch (error) {
    console.error('Error searching medicine info:', error);
    return null;
  }
}

// Helper function to search for symptom information
async function searchSymptomInfo(symptoms) {
  try {
    const searchQuery = `${symptoms} symptoms causes treatment`;

    return {
      searchQuery,
      possibleCauses: await getPossibleCauses(symptoms),
      generalTreatment: await getGeneralTreatment(symptoms),
      whenToSeeDoctor: await getWhenToSeeDoctor(symptoms),
      webSources: [
        `https://www.mayoclinic.org/search/search-results?q=${encodeURIComponent(symptoms)}`,
        `https://www.healthline.com/search?q1=${encodeURIComponent(symptoms)}`,
        `https://www.webmd.com/search/search_results/default.aspx?query=${encodeURIComponent(symptoms)}`
      ]
    };
  } catch (error) {
    console.error('Error searching symptom info:', error);
    return null;
  }
}

// Helper functions for additional medicine information
async function getAdditionalUses(medicineName) {
  // This would typically make an API call to a medical database
  const commonUses = {
    'paracetamol': ['Pain relief', 'Fever reduction', 'Headache', 'Muscle pain'],
    'ibuprofen': ['Anti-inflammatory', 'Pain relief', 'Fever reduction', 'Arthritis'],
    'amoxicillin': ['Bacterial infections', 'Respiratory infections', 'Urinary tract infections'],
    'cetirizine': ['Allergies', 'Hay fever', 'Skin reactions', 'Itching'],
    'omeprazole': ['Acid reflux', 'Heartburn', 'Stomach ulcers', 'GERD']
  };

  return commonUses[medicineName.toLowerCase()] || ['General therapeutic use'];
}

async function getDrugInteractions(medicineName) {
  // This would typically query a drug interaction database
  const commonInteractions = {
    'paracetamol': ['Warfarin (blood thinner)', 'Alcohol (liver damage risk)'],
    'ibuprofen': ['Blood thinners', 'ACE inhibitors', 'Diuretics'],
    'amoxicillin': ['Oral contraceptives', 'Methotrexate'],
    'cetirizine': ['Alcohol', 'CNS depressants'],
    'omeprazole': ['Clopidogrel', 'Digoxin', 'Iron supplements']
  };

  return commonInteractions[medicineName.toLowerCase()] || ['Consult healthcare provider'];
}

async function getAlternativeMedicines(medicineName) {
  const alternatives = {
    'paracetamol': ['Ibuprofen', 'Aspirin', 'Naproxen'],
    'ibuprofen': ['Paracetamol', 'Aspirin', 'Diclofenac'],
    'amoxicillin': ['Azithromycin', 'Cephalexin', 'Doxycycline'],
    'cetirizine': ['Loratadine', 'Fexofenadine', 'Diphenhydramine'],
    'omeprazole': ['Lansoprazole', 'Esomeprazole', 'Pantoprazole']
  };

  return alternatives[medicineName.toLowerCase()] || ['Consult healthcare provider for alternatives'];
}

async function getPossibleCauses(symptoms) {
  const causes = {
    'headache': ['Stress', 'Dehydration', 'Eye strain', 'Sinus congestion'],
    'fever': ['Viral infection', 'Bacterial infection', 'Inflammation'],
    'cough': ['Cold', 'Flu', 'Allergies', 'Respiratory infection'],
    'stomach pain': ['Indigestion', 'Food poisoning', 'Gastritis', 'Ulcer']
  };

  const symptomKey = symptoms.toLowerCase();
  for (const [key, value] of Object.entries(causes)) {
    if (symptomKey.includes(key)) {
      return value;
    }
  }

  return ['Various medical conditions - consult healthcare provider'];
}

async function getGeneralTreatment(symptoms) {
  const treatments = {
    'headache': ['Rest', 'Hydration', 'Pain relievers', 'Cold/warm compress'],
    'fever': ['Rest', 'Fluids', 'Fever reducers', 'Cool environment'],
    'cough': ['Throat lozenges', 'Warm liquids', 'Humidifier', 'Cough suppressants'],
    'stomach pain': ['Bland diet', 'Hydration', 'Antacids', 'Rest']
  };

  const symptomKey = symptoms.toLowerCase();
  for (const [key, value] of Object.entries(treatments)) {
    if (symptomKey.includes(key)) {
      return value;
    }
  }

  return ['Consult healthcare provider for appropriate treatment'];
}

async function getWhenToSeeDoctor(symptoms) {
  return [
    'Symptoms persist for more than 3 days',
    'Symptoms worsen despite treatment',
    'Severe or unusual symptoms develop',
    'You have underlying health conditions',
    'You are taking other medications'
  ];
}

// Calculate relevance score based on symptom matching
function calculateRelevanceScore(medicine, symptomsArray) {
  let score = 0;

  if (medicine.symptoms) {
    symptomsArray.forEach(userSymptom => {
      medicine.symptoms.forEach(medicineSymptom => {
        if (medicineSymptom.toLowerCase().includes(userSymptom.toLowerCase()) ||
            userSymptom.toLowerCase().includes(medicineSymptom.toLowerCase())) {
          score += 10;
        }
      });
    });
  }

  // Bonus points for exact name matches
  symptomsArray.forEach(symptom => {
    if (medicine.name.toLowerCase().includes(symptom.toLowerCase()) ||
        medicine.description.toLowerCase().includes(symptom.toLowerCase())) {
      score += 5;
    }
  });

  return score;
}

// Generate personalized note based on user profile
function generatePersonalizedNote(medicine, userProfile) {
  if (!userProfile) return null;

  let notes = [];

  if (userProfile.age && userProfile.age > 65) {
    notes.push('Consider lower dosage due to age');
  }

  if (userProfile.allergies && userProfile.allergies.length > 0) {
    const hasAllergy = userProfile.allergies.some(allergy =>
      medicine.name.toLowerCase().includes(allergy.toLowerCase()) ||
      medicine.activeIngredients?.some(ingredient =>
        ingredient.toLowerCase().includes(allergy.toLowerCase())
      )
    );
    if (hasAllergy) {
      notes.push('⚠️ ALLERGY ALERT: Check with healthcare provider');
    }
  }

  if (userProfile.conditions && userProfile.conditions.length > 0) {
    if (userProfile.conditions.includes('diabetes') && medicine.name.toLowerCase().includes('steroid')) {
      notes.push('Monitor blood sugar levels closely');
    }
    if (userProfile.conditions.includes('hypertension') && medicine.category === 'Anti-inflammatory') {
      notes.push('May affect blood pressure - monitor closely');
    }
  }

  return notes.length > 0 ? notes.join('. ') : null;
}

// Generate safety warning based on user profile
function generateSafetyWarning(medicine, userProfile) {
  if (!userProfile) return null;

  let warnings = [];

  if (medicine.contraindications) {
    medicine.contraindications.split(',').forEach(contraindication => {
      if (userProfile.conditions && userProfile.conditions.some(condition =>
        contraindication.toLowerCase().includes(condition.toLowerCase())
      )) {
        warnings.push(`Contraindicated with ${contraindication.trim()}`);
      }
    });
  }

  if (userProfile.currentMedications && userProfile.currentMedications.length > 0) {
    warnings.push('Check for drug interactions with current medications');
  }

  return warnings.length > 0 ? warnings.join('. ') : null;
}

// API endpoint for external medicine search (used by frontend)
router.post('/from-api', async (req, res) => {
  try {
    const { query, limit = 20, searchType = 'general' } = req.body;

    if (!query || query.trim() === '') {
      return res.status(400).json({ message: 'Query parameter is required' });
    }

    console.log('Medicine API search request:', { query, limit, searchType });

    // Search local database first
    let searchQuery = {};

    if (searchType === 'name') {
      // Search by medicine name
      searchQuery = {
        $or: [
          { name: { $regex: query, $options: 'i' } },
          { genericName: { $regex: query, $options: 'i' } }
        ]
      };
    } else {
      // General search including symptoms
      searchQuery = {
        $or: [
          { name: { $regex: query, $options: 'i' } },
          { genericName: { $regex: query, $options: 'i' } },
          { description: { $regex: query, $options: 'i' } },
          { symptoms: { $in: [new RegExp(query, 'i')] } },
          { category: { $regex: query, $options: 'i' } }
        ]
      };
    }

    const medicines = await Medicine.find(searchQuery)
      .limit(parseInt(limit))
      .sort({ name: 1 });

    // Mark medicines as API enhanced
    const enhancedMedicines = medicines.map(medicine => ({
      ...medicine.toObject(),
      api_enhanced: true,
      source: 'database'
    }));

    res.json({
      medicines: enhancedMedicines,
      total: enhancedMedicines.length,
      query: query,
      searchType: searchType,
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('Error in medicine API search:', error);
    res.status(500).json({ message: 'Server error', error: error.message });
  }
});

module.exports = router;