const express = require('express');
const router = express.Router();
const authMiddleware = require('../middleware/auth');
const axios = require('axios');

// Alert model (you can create a proper MongoDB model later)
let alerts = [
  {
    id: 1,
    userId: 'default',
    title: 'Medicine Reminder',
    message: 'Time to take your blood pressure medication',
    type: 'medicine',
    priority: 'high',
    status: 'active',
    scheduledTime: new Date(Date.now() + 2 * 60 * 60 * 1000).toISOString(), // 2 hours from now
    createdAt: new Date().toISOString(),
    recurring: true,
    medicineInfo: {
      name: 'Lisinopril',
      dosage: '10mg',
      frequency: 'Once daily'
    }
  },
  {
    id: 2,
    userId: 'default',
    title: 'Doctor Appointment',
    message: 'Cardiology appointment with Dr. Sarah Johnson tomorrow at 2 PM',
    type: 'appointment',
    priority: 'high',
    status: 'active',
    scheduledTime: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(), // 24 hours from now
    createdAt: new Date().toISOString(),
    recurring: false
  }
];

// Get all alerts for user
router.get('/', authMiddleware, async (req, res) => {
  try {
    const userAlerts = alerts.filter(alert => 
      alert.userId === req.user.id || alert.userId === 'default'
    );
    
    res.json({
      alerts: userAlerts,
      total: userAlerts.length,
      active: userAlerts.filter(a => a.status === 'active').length
    });
  } catch (error) {
    console.error('Error fetching alerts:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Create new alert
router.post('/', authMiddleware, async (req, res) => {
  try {
    const { title, message, type, priority, scheduledTime, recurring, medicineInfo } = req.body;
    
    const newAlert = {
      id: Date.now(),
      userId: req.user.id,
      title,
      message,
      type: type || 'reminder',
      priority: priority || 'medium',
      status: 'active',
      scheduledTime: scheduledTime || new Date().toISOString(),
      createdAt: new Date().toISOString(),
      recurring: recurring || false,
      medicineInfo
    };
    
    alerts.push(newAlert);
    
    res.status(201).json({
      message: 'Alert created successfully',
      alert: newAlert
    });
  } catch (error) {
    console.error('Error creating alert:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Create medicine reminder alert from recommendation
router.post('/medicine-reminder', authMiddleware, async (req, res) => {
  try {
    const { medicineId, symptoms, reminderTime, frequency } = req.body;
    
    // Get medicine details
    const Medicine = require('../models/medicine');
    const medicine = await Medicine.findById(medicineId);
    
    if (!medicine) {
      return res.status(404).json({ message: 'Medicine not found' });
    }
    
    // Create medicine reminder alert
    const reminderAlert = {
      id: Date.now(),
      userId: req.user.id,
      title: `Medicine Reminder: ${medicine.name}`,
      message: `Time to take ${medicine.name} for ${symptoms}. Dosage: ${medicine.dosage}`,
      type: 'medicine',
      priority: 'high',
      status: 'active',
      scheduledTime: reminderTime || new Date(Date.now() + 60 * 60 * 1000).toISOString(), // 1 hour from now
      createdAt: new Date().toISOString(),
      recurring: true,
      medicineInfo: {
        id: medicine._id,
        name: medicine.name,
        dosage: medicine.dosage,
        frequency: frequency || 'As prescribed',
        symptoms: symptoms,
        sideEffects: medicine.sideEffects,
        contraindications: medicine.contraindications
      }
    };
    
    alerts.push(reminderAlert);
    
    res.status(201).json({
      message: 'Medicine reminder created successfully',
      alert: reminderAlert
    });
  } catch (error) {
    console.error('Error creating medicine reminder:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Update alert status
router.put('/:id', authMiddleware, async (req, res) => {
  try {
    const alertId = parseInt(req.params.id);
    const { status, title, message, scheduledTime } = req.body;
    
    const alertIndex = alerts.findIndex(alert => 
      alert.id === alertId && (alert.userId === req.user.id || alert.userId === 'default')
    );
    
    if (alertIndex === -1) {
      return res.status(404).json({ message: 'Alert not found' });
    }
    
    // Update alert
    if (status) alerts[alertIndex].status = status;
    if (title) alerts[alertIndex].title = title;
    if (message) alerts[alertIndex].message = message;
    if (scheduledTime) alerts[alertIndex].scheduledTime = scheduledTime;
    
    alerts[alertIndex].updatedAt = new Date().toISOString();
    
    res.json({
      message: 'Alert updated successfully',
      alert: alerts[alertIndex]
    });
  } catch (error) {
    console.error('Error updating alert:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Delete alert
router.delete('/:id', authMiddleware, async (req, res) => {
  try {
    const alertId = parseInt(req.params.id);
    
    const alertIndex = alerts.findIndex(alert => 
      alert.id === alertId && (alert.userId === req.user.id || alert.userId === 'default')
    );
    
    if (alertIndex === -1) {
      return res.status(404).json({ message: 'Alert not found' });
    }
    
    alerts.splice(alertIndex, 1);
    
    res.json({ message: 'Alert deleted successfully' });
  } catch (error) {
    console.error('Error deleting alert:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

// Get medicine recommendations with alert integration
router.post('/recommend-with-alerts', authMiddleware, async (req, res) => {
  try {
    const { symptoms, createReminders } = req.body;
    
    // Get medicine recommendations
    const recommendResponse = await axios.post('http://localhost:5000/api/medicines/recommend', {
      symptoms,
      userProfile: { id: req.user.id }
    });
    
    const recommendations = recommendResponse.data;
    
    // If user wants to create reminders, create alerts for top medicines
    if (createReminders && recommendations.medicines.length > 0) {
      const topMedicines = recommendations.medicines.slice(0, 3); // Top 3 medicines
      
      for (const medicine of topMedicines) {
        const reminderAlert = {
          id: Date.now() + Math.random(),
          userId: req.user.id,
          title: `Consider: ${medicine.name}`,
          message: `${medicine.name} may help with ${symptoms}. Consult your doctor before taking.`,
          type: 'medicine_suggestion',
          priority: medicine.relevanceScore > 20 ? 'high' : 'medium',
          status: 'active',
          scheduledTime: new Date(Date.now() + 30 * 60 * 1000).toISOString(), // 30 minutes from now
          createdAt: new Date().toISOString(),
          recurring: false,
          medicineInfo: {
            id: medicine._id,
            name: medicine.name,
            dosage: medicine.dosage,
            symptoms: symptoms,
            relevanceScore: medicine.relevanceScore,
            webInfo: medicine.webInfo
          }
        };
        
        alerts.push(reminderAlert);
      }
    }
    
    res.json({
      ...recommendations,
      alertsCreated: createReminders ? topMedicines.length : 0,
      message: createReminders ? 'Medicine recommendations saved as alerts' : 'Medicine recommendations retrieved'
    });
    
  } catch (error) {
    console.error('Error getting recommendations with alerts:', error);
    res.status(500).json({ message: 'Server error' });
  }
});

module.exports = router;
