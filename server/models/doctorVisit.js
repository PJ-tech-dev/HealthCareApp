const mongoose = require('mongoose');

const doctorVisitSchema = new mongoose.Schema({
  username: { type: String, required: true },
  doctorId: { type: mongoose.Schema.Types.ObjectId, ref: 'Doctor', required: true },
  date: { type: Date, default: Date.now },
  notes: { type: String, default: '' },
  visitType: {
    type: String,
    enum: ['consultation', 'follow-up', 'emergency', 'routine-checkup', 'specialist-referral'],
    default: 'consultation'
  },
  symptoms: { type: String, default: '' },
  diagnosis: { type: String, default: '' },
  prescription: { type: String, default: '' },
  nextAppointment: { type: Date },
  rating: { type: Number, min: 1, max: 5 },
  review: { type: String, default: '' },
  cost: { type: Number, default: 0 },
  status: {
    type: String,
    enum: ['scheduled', 'completed', 'cancelled', 'no-show'],
    default: 'completed'
  },
  createdAt: { type: Date, default: Date.now },
  updatedAt: { type: Date, default: Date.now }
});

// Update the updatedAt field before saving
doctorVisitSchema.pre('save', function(next) {
  this.updatedAt = Date.now();
  next();
});

module.exports = mongoose.model('DoctorVisit', doctorVisitSchema);