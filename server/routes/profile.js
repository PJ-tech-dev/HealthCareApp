const express = require('express');
const router = express.Router();
const User = require('../models/user');
const auth = require('../middleware/auth');

// Get user profile
router.get('/profile', auth, async (req, res) => {
  try {
    const user = await User.findById(req.user.id).select('-password -passwordResetToken -emailVerificationToken');
    
    if (!user) {
      return res.status(404).json({ message: 'User not found' });
    }

    // Format the response to match the frontend structure
    const profileData = {
      name: user.profile?.firstName && user.profile?.lastName 
        ? `${user.profile.firstName} ${user.profile.lastName}` 
        : user.displayName || user.username,
      email: user.email || '',
      phone: user.profile?.phone || '',
      dateOfBirth: user.profile?.dateOfBirth || '',
      gender: user.profile?.gender || '',
      bloodType: user.medicalInfo?.bloodType || '',
      height: user.medicalInfo?.height || '',
      weight: user.medicalInfo?.weight || '',
      
      // Medical History
      chronicConditions: user.medicalInfo?.chronicConditions || [],
      allergies: user.medicalInfo?.allergies || [],
      currentMedications: user.medicalInfo?.currentMedications || [],
      pastSurgeries: user.medicalInfo?.pastSurgeries || [],
      familyHistory: user.medicalInfo?.familyHistory || [],
      
      // Lifestyle Information
      smokingStatus: user.medicalInfo?.smokingStatus || '',
      alcoholConsumption: user.medicalInfo?.alcoholConsumption || '',
      exerciseFrequency: user.medicalInfo?.exerciseFrequency || '',
      dietType: user.medicalInfo?.dietType || '',
      sleepHours: user.medicalInfo?.sleepHours || '',
      stressLevel: user.medicalInfo?.stressLevel || '',
      
      // Emergency Contact
      emergencyContactName: user.profile?.emergencyContact?.name || '',
      emergencyContactPhone: user.profile?.emergencyContact?.phone || '',
      emergencyContactRelation: user.profile?.emergencyContact?.relationship || '',
      
      // Preferences
      preferredLanguage: user.settings?.preferences?.language || 'English',
      notificationPreferences: {
        email: user.settings?.notifications?.email || true,
        sms: user.settings?.notifications?.sms || false,
        push: user.settings?.notifications?.push || true
      }
    };

    res.json(profileData);
  } catch (error) {
    console.error('Error fetching profile:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Update user profile
router.put('/profile', auth, async (req, res) => {
  try {
    const user = await User.findById(req.user.id);
    
    if (!user) {
      return res.status(404).json({ message: 'User not found' });
    }

    const {
      name,
      email,
      phone,
      dateOfBirth,
      gender,
      bloodType,
      height,
      weight,
      chronicConditions,
      allergies,
      currentMedications,
      pastSurgeries,
      familyHistory,
      smokingStatus,
      alcoholConsumption,
      exerciseFrequency,
      dietType,
      sleepHours,
      stressLevel,
      emergencyContactName,
      emergencyContactPhone,
      emergencyContactRelation,
      preferredLanguage,
      notificationPreferences
    } = req.body;

    // Update basic profile information
    if (name) {
      const nameParts = name.split(' ');
      user.profile = user.profile || {};
      user.profile.firstName = nameParts[0] || '';
      user.profile.lastName = nameParts.slice(1).join(' ') || '';
      user.displayName = name;
    }

    if (email) user.email = email;
    
    // Update profile fields
    user.profile = user.profile || {};
    if (phone) user.profile.phone = phone;
    if (dateOfBirth) user.profile.dateOfBirth = new Date(dateOfBirth);
    if (gender) user.profile.gender = gender;

    // Update emergency contact
    user.profile.emergencyContact = user.profile.emergencyContact || {};
    if (emergencyContactName) user.profile.emergencyContact.name = emergencyContactName;
    if (emergencyContactPhone) user.profile.emergencyContact.phone = emergencyContactPhone;
    if (emergencyContactRelation) user.profile.emergencyContact.relationship = emergencyContactRelation;

    // Update medical information
    user.medicalInfo = user.medicalInfo || {};
    if (bloodType) user.medicalInfo.bloodType = bloodType;
    if (height) user.medicalInfo.height = parseFloat(height);
    if (weight) user.medicalInfo.weight = parseFloat(weight);
    if (chronicConditions) user.medicalInfo.chronicConditions = chronicConditions.filter(c => c.trim());
    if (allergies) user.medicalInfo.allergies = allergies.filter(a => a.trim());
    if (currentMedications) user.medicalInfo.currentMedications = currentMedications.filter(m => m.trim());
    if (pastSurgeries) user.medicalInfo.pastSurgeries = pastSurgeries.filter(s => s.trim());
    if (familyHistory) user.medicalInfo.familyHistory = familyHistory.filter(h => h.trim());
    
    // Update lifestyle information
    if (smokingStatus) user.medicalInfo.smokingStatus = smokingStatus;
    if (alcoholConsumption) user.medicalInfo.alcoholConsumption = alcoholConsumption;
    if (exerciseFrequency) user.medicalInfo.exerciseFrequency = exerciseFrequency;
    if (dietType) user.medicalInfo.dietType = dietType;
    if (sleepHours) user.medicalInfo.sleepHours = parseFloat(sleepHours);
    if (stressLevel) user.medicalInfo.stressLevel = stressLevel;

    // Update settings
    user.settings = user.settings || {};
    user.settings.preferences = user.settings.preferences || {};
    user.settings.notifications = user.settings.notifications || {};
    
    if (preferredLanguage) user.settings.preferences.language = preferredLanguage;
    
    if (notificationPreferences) {
      user.settings.notifications.email = notificationPreferences.email;
      user.settings.notifications.sms = notificationPreferences.sms;
      user.settings.notifications.push = notificationPreferences.push;
    }

    await user.save();

    res.json({ message: 'Profile updated successfully' });
  } catch (error) {
    console.error('Error updating profile:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Get user health summary for AI chatbot
router.get('/health-summary', auth, async (req, res) => {
  try {
    const user = await User.findById(req.user.id).select('profile medicalInfo settings');
    
    if (!user) {
      return res.status(404).json({ message: 'User not found' });
    }

    // Create a comprehensive health summary for AI context
    const healthSummary = {
      personalInfo: {
        age: user.profile?.dateOfBirth ? 
          Math.floor((Date.now() - new Date(user.profile.dateOfBirth).getTime()) / (365.25 * 24 * 60 * 60 * 1000)) : null,
        gender: user.profile?.gender,
        height: user.medicalInfo?.height,
        weight: user.medicalInfo?.weight,
        bmi: user.medicalInfo?.height && user.medicalInfo?.weight ? 
          (user.medicalInfo.weight / Math.pow(user.medicalInfo.height / 100, 2)).toFixed(1) : null
      },
      medicalHistory: {
        bloodType: user.medicalInfo?.bloodType,
        chronicConditions: user.medicalInfo?.chronicConditions || [],
        allergies: user.medicalInfo?.allergies || [],
        currentMedications: user.medicalInfo?.currentMedications || [],
        pastSurgeries: user.medicalInfo?.pastSurgeries || [],
        familyHistory: user.medicalInfo?.familyHistory || []
      },
      lifestyle: {
        smokingStatus: user.medicalInfo?.smokingStatus,
        alcoholConsumption: user.medicalInfo?.alcoholConsumption,
        exerciseFrequency: user.medicalInfo?.exerciseFrequency,
        dietType: user.medicalInfo?.dietType,
        sleepHours: user.medicalInfo?.sleepHours,
        stressLevel: user.medicalInfo?.stressLevel
      },
      preferences: {
        language: user.settings?.preferences?.language || 'English'
      }
    };

    res.json(healthSummary);
  } catch (error) {
    console.error('Error fetching health summary:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

module.exports = router;
