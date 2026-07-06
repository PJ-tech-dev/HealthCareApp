const mongoose = require('mongoose');

const symptomSchema = new mongoose.Schema({
  username: { type: String, required: true },
  symptoms: { type: String, required: true },
  createdAt: { type: Date, default: Date.now }
});

module.exports = mongoose.model('Symptom', symptomSchema); 