const mongoose = require('mongoose');

const userSchema = new mongoose.Schema({
  username: {
    type: String,
    required: true,
    unique: true,
    trim: true,
    minlength: 3
  },
  email: {
    type: String,
    sparse: true, // Allows multiple null values but ensures uniqueness for non-null values
    trim: true,
    lowercase: true,
    default: undefined // Use undefined instead of null to work with sparse index
  },
  password: {
    type: String,
    required: true,
    minlength: 6
  },
  role: {
    type: String,
    enum: ['user', 'admin', 'doctor'],
    default: 'user'
  },

  // Secure profile fields (minimal data exposure)
  displayName: {
    type: String,
    default: '',
    maxlength: 50,
    trim: true
  },
  initials: {
    type: String,
    default: '',
    maxlength: 5,
    trim: true
  },
  preferredName: {
    type: String,
    default: '',
    maxlength: 30,
    trim: true
  },

  // Security settings
  securitySettings: {
    twoFactorEnabled: { type: Boolean, default: false },
    twoFactorSecret: { type: String, default: '' }, // Encrypted
    backupCodes: [{ type: String }], // Encrypted
    loginNotifications: { type: Boolean, default: true },
    dataEncryption: { type: Boolean, default: true },
    sessionTimeout: { type: Number, default: 30, min: 5, max: 120 },
    lastPasswordChange: { type: Date, default: Date.now },
    passwordHistory: [{
      hash: String,
      createdAt: { type: Date, default: Date.now }
    }] // Store last 5 password hashes to prevent reuse
  },

  // Privacy settings
  privacySettings: {
    profileVisibility: {
      type: String,
      enum: ['private', 'limited', 'public'],
      default: 'private'
    },
    dataSharing: { type: Boolean, default: false },
    analyticsOptOut: { type: Boolean, default: true },
    marketingOptOut: { type: Boolean, default: true },
    dataRetentionDays: { type: Number, default: 365 }
  },
  // Enhanced profile information
  profile: {
    firstName: { type: String, default: '' },
    lastName: { type: String, default: '' },
    dateOfBirth: { type: Date },
    gender: {
      type: String,
      enum: ['male', 'female', 'other', 'prefer-not-to-say'],
      default: 'prefer-not-to-say'
    },
    phone: { type: String, default: '' },
    address: {
      street: { type: String, default: '' },
      city: { type: String, default: '' },
      state: { type: String, default: '' },
      zipCode: { type: String, default: '' },
      country: { type: String, default: '' }
    },
    emergencyContact: {
      name: { type: String, default: '' },
      relationship: { type: String, default: '' },
      phone: { type: String, default: '' }
    },
    profilePicture: { type: String, default: '' },
    bio: { type: String, default: '' }
  },
  // Medical information
  medicalInfo: {
    bloodType: {
      type: String,
      enum: ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'unknown'],
      default: 'unknown'
    },
    height: { type: Number }, // in cm
    weight: { type: Number }, // in kg
    allergies: [{ type: String }],
    chronicConditions: [{ type: String }],
    currentMedications: [{ type: String }],
    pastSurgeries: [{ type: String }],
    familyHistory: [{ type: String }],
    insuranceProvider: { type: String, default: '' },
    insuranceNumber: { type: String, default: '' },

    // Lifestyle Information
    smokingStatus: {
      type: String,
      enum: ['never', 'former', 'current'],
      default: 'never'
    },
    alcoholConsumption: {
      type: String,
      enum: ['never', 'rarely', 'occasionally', 'regularly'],
      default: 'never'
    },
    exerciseFrequency: {
      type: String,
      enum: ['never', 'rarely', 'sometimes', 'regularly', 'daily'],
      default: 'sometimes'
    },
    dietType: {
      type: String,
      enum: ['omnivore', 'vegetarian', 'vegan', 'keto', 'mediterranean', 'other'],
      default: 'omnivore'
    },
    sleepHours: { type: Number, default: 8 },
    stressLevel: {
      type: String,
      enum: ['low', 'moderate', 'high', 'very-high'],
      default: 'moderate'
    }
  },
  // Account settings
  settings: {
    notifications: {
      email: { type: Boolean, default: true },
      sms: { type: Boolean, default: false },
      push: { type: Boolean, default: true },
      appointmentReminders: { type: Boolean, default: true },
      healthTips: { type: Boolean, default: true }
    },
    privacy: {
      profileVisibility: {
        type: String,
        enum: ['public', 'private', 'doctors-only'],
        default: 'private'
      },
      shareDataForResearch: { type: Boolean, default: false }
    },
    preferences: {
      language: { type: String, default: 'en' },
      timezone: { type: String, default: 'UTC' },
      theme: {
        type: String,
        enum: ['light', 'dark', 'auto'],
        default: 'auto'
      }
    }
  },
  // Account status
  isActive: { type: Boolean, default: true },
  isEmailVerified: { type: Boolean, default: false },
  isPhoneVerified: { type: Boolean, default: false },
  lastLogin: { type: Date },
  loginAttempts: { type: Number, default: 0 },
  lockUntil: { type: Date },
  passwordResetToken: { type: String },
  passwordResetExpires: { type: Date },
  emailVerificationToken: { type: String },
  emailVerificationExpires: { type: Date },
  createdAt: {
    type: Date,
    default: Date.now
  },
  updatedAt: {
    type: Date,
    default: Date.now
  }
});

// Virtual for account lock status
userSchema.virtual('isLocked').get(function() {
  return !!(this.lockUntil && this.lockUntil > Date.now());
});

// Update the updatedAt field before saving
userSchema.pre('save', function(next) {
  this.updatedAt = Date.now();
  next();
});

// Method to increment login attempts
userSchema.methods.incLoginAttempts = function() {
  // If we have a previous lock that has expired, restart at 1
  if (this.lockUntil && this.lockUntil < Date.now()) {
    return this.updateOne({
      $unset: { lockUntil: 1 },
      $set: { loginAttempts: 1 }
    });
  }

  const updates = { $inc: { loginAttempts: 1 } };

  // Lock account after 5 failed attempts for 2 hours
  if (this.loginAttempts + 1 >= 5 && !this.isLocked) {
    updates.$set = { lockUntil: Date.now() + 2 * 60 * 60 * 1000 }; // 2 hours
  }

  return this.updateOne(updates);
};

// Method to reset login attempts
userSchema.methods.resetLoginAttempts = function() {
  return this.updateOne({
    $unset: { loginAttempts: 1, lockUntil: 1 },
    $set: { lastLogin: Date.now() }
  });
};

// Add indexes
userSchema.index({ email: 1 }, { sparse: true });
userSchema.index({ 'profile.phone': 1 }, { sparse: true });
userSchema.index({ role: 1 });
userSchema.index({ isActive: 1 });
userSchema.index({ createdAt: -1 });

// Prevent model overwrite error
module.exports = mongoose.models.User || mongoose.model('User', userSchema);