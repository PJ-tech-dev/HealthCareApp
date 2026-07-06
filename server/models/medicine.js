const mongoose = require('mongoose');

const medicineSchema = new mongoose.Schema({
  name: { type: String, required: true },
  genericName: { type: String },
  type: { type: String, enum: ['tablet', 'capsule', 'syrup', 'injection', 'cream', 'drops', 'inhaler'], default: 'tablet' },
  category: { type: String, required: true },
  description: { type: String, required: true },
  dosage: { type: String, required: true },
  usage: { type: String },
  sideEffects: { type: String },
  contraindications: { type: String },
  price: { type: Number, required: true },
  manufacturer: { type: String },
  prescriptionRequired: { type: Boolean, default: false },
  symptoms: [{ type: String }], // Array of symptoms this medicine treats
  activeIngredients: [{ type: String }],
  strength: { type: String },
  packSize: { type: String },
  expiryMonths: { type: Number, default: 24 },
  storageInstructions: { type: String, default: 'Store in a cool, dry place' },

  // Legacy fields for backward compatibility
  keyword: { type: String },
  allopathy: { type: String },
  naturopathy: { type: String }
}, {
  timestamps: true
});

// Add text index for search functionality
medicineSchema.index({
  name: 'text',
  genericName: 'text',
  description: 'text',
  symptoms: 'text',
  category: 'text'
});

module.exports = mongoose.models.Medicine || mongoose.model('Medicine', medicineSchema);