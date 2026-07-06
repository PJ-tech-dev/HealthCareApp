const express = require('express');
const Medicine = require('../models/medicine');
const authMiddleware = require('../middleware/auth');

const router = express.Router();

// Create recommendation card
router.post('/create', async (req, res) => {
  try {
    const { symptoms, userProfile, context = 'routine' } = req.body;

    if (!symptoms || symptoms.trim() === '') {
      return res.status(400).json({ message: 'Symptoms are required' });
    }

    console.log('Creating recommendation card:', { symptoms, userProfile, context });

    // Search for medicines based on symptoms
    const symptomsArray = symptoms.trim().split(',').map(s => s.trim());
    const query = {
      $or: [
        { symptoms: { $in: symptomsArray.map(s => new RegExp(s, 'i')) } },
        { name: { $regex: symptoms, $options: 'i' } },
        { description: { $regex: symptoms, $options: 'i' } }
      ]
    };

    const medicines = await Medicine.find(query).limit(10);

    // Create recommendation card data
    const recommendationCard = {
      id: Date.now().toString(),
      symptoms: symptoms,
      userProfile: userProfile,
      context: context,
      medicines: medicines.map(medicine => ({
        ...medicine.toObject(),
        relevanceScore: calculateRelevanceScore(medicine, symptomsArray),
        personalizedNote: generatePersonalizedNote(medicine, userProfile),
        safetyWarning: generateSafetyWarning(medicine, userProfile)
      })),
      createdAt: new Date().toISOString(),
      totalResults: medicines.length
    };

    res.json({
      recommendationCard,
      success: true,
      message: 'Recommendation card created successfully'
    });

  } catch (error) {
    console.error('Error creating recommendation card:', error);
    res.status(500).json({ message: 'Server error', error: error.message });
  }
});

// Get recommendation suggestions
router.get('/suggestions', async (req, res) => {
  try {
    const { category, limit = 10 } = req.query;

    let query = {};
    if (category && category !== 'all') {
      query.category = { $regex: category, $options: 'i' };
    }

    const suggestions = await Medicine.find(query)
      .limit(parseInt(limit))
      .sort({ name: 1 });

    res.json({
      suggestions: suggestions.map(medicine => ({
        id: medicine._id,
        name: medicine.name,
        category: medicine.category,
        description: medicine.description,
        symptoms: medicine.symptoms
      })),
      total: suggestions.length,
      category: category || 'all'
    });

  } catch (error) {
    console.error('Error fetching suggestions:', error);
    res.status(500).json({ message: 'Server error', error: error.message });
  }
});

// Record interaction with recommendation
router.post('/:cardId/interact', async (req, res) => {
  try {
    const { cardId } = req.params;
    const { interaction_type, medicine_id, interaction_data } = req.body;

    console.log('Recording interaction:', { cardId, interaction_type, medicine_id });

    // In a real implementation, you would save this to a database
    // For now, just return success
    res.json({
      success: true,
      message: 'Interaction recorded successfully',
      cardId,
      interaction_type
    });

  } catch (error) {
    console.error('Error recording interaction:', error);
    res.status(500).json({ message: 'Server error', error: error.message });
  }
});

// Helper functions (copied from medicines.js)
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

  return notes.length > 0 ? notes.join('. ') : null;
}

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

module.exports = router;
