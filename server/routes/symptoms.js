const express = require('express');
const Symptom = require('../models/symptom');
const authMiddleware = require('../middleware/auth');

const router = express.Router();

// Submit symptoms
router.post('/', authMiddleware, async (req, res) => {
  const { username, symptoms } = req.body;
  if (!username || !symptoms) {
    return res.status(400).json({ message: 'Username and symptoms required' });
  }
  const symptom = new Symptom({ username, symptoms });
  await symptom.save();
  res.json(symptom);
});

// Get symptoms by username
router.get('/:username', authMiddleware, async (req, res) => {
  const symptoms = await Symptom.find({ username: req.params.username });
  res.json(symptoms);
});

module.exports = router; 