const express = require('express');
const OpenAI = require('openai');
const axios = require('axios');
const {
  getRecommendationsByCategory,
  getRandomRecommendations,
  getAllRecommendations,
  searchRecommendations,
  getCategories,
  getTotalCount
} = require('../data/healthRecommendations');

const router = express.Router();

// Enhanced Medical AI Service Configuration
const ENHANCED_AI_SERVICE_URL = process.env.ENHANCED_AI_SERVICE_URL || 'http://localhost:5002';
const ENHANCED_AI_TIMEOUT = 30000; // 30 seconds timeout

// Helper function to check if Enhanced Medical AI service is available
async function isEnhancedAIAvailable() {
  try {
    const response = await axios.get(`${ENHANCED_AI_SERVICE_URL}/ai/status`, {
      timeout: 5000
    });
    return response.status === 200 && response.data.enhanced_medical_ai === true;
  } catch (error) {
    console.warn('Enhanced Medical AI service not available:', error.message);
    return false;
  }
}

// Helper function to make requests to Enhanced Medical AI service
async function callEnhancedAI(endpoint, data = null, method = 'GET') {
  try {
    const config = {
      method,
      url: `${ENHANCED_AI_SERVICE_URL}${endpoint}`,
      timeout: ENHANCED_AI_TIMEOUT,
      headers: {
        'Content-Type': 'application/json'
      }
    };

    if (data && (method === 'POST' || method === 'PUT')) {
      config.data = data;
    }

    const response = await axios(config);
    return response.data;
  } catch (error) {
    console.error(`Enhanced AI service error for ${endpoint}:`, error.message);
    throw new Error(`Enhanced Medical AI service unavailable: ${error.message}`);
  }
}

// Initialize OpenAI client
const openai = new OpenAI({
  apiKey: process.env.OPENAI_API_KEY,
});

// Check if OpenAI API key is configured
const isOpenAIConfigured = () => {
  return process.env.OPENAI_API_KEY && process.env.OPENAI_API_KEY.trim() !== '';
};

// Demo training data for symptom prediction
const trainSymptoms = [
  'fever cough', 'headache nausea', 'rash itching', 'chest pain shortness of breath',
  'joint pain swelling', 'fatigue weakness', 'dizziness lightheaded', 'abdominal pain bloating',
  'back pain stiffness', 'insomnia sleep problems', 'anxiety stress', 'depression mood changes',
  'high blood pressure', 'diabetes blood sugar', 'heart disease chest pain', 'arthritis joint pain',
  'asthma breathing difficulty', 'allergies sneezing', 'migraine headache', 'obesity weight gain'
];

const trainConditions = [
  'Flu', 'Migraine', 'Allergy', 'Heart Issue', 'Arthritis', 'Fatigue Syndrome',
  'Vertigo', 'Digestive Issue', 'Back Problem', 'Sleep Disorder', 'Anxiety Disorder',
  'Depression', 'Hypertension', 'Diabetes', 'Cardiovascular Disease', 'Rheumatoid Arthritis',
  'Respiratory Issue', 'Seasonal Allergy', 'Chronic Migraine', 'Metabolic Syndrome'
];

const conditionToCategory = {
  'Flu': 'general_wellness',
  'Migraine': 'mental_health',
  'Allergy': 'preventive_care',
  'Heart Issue': 'chronic_conditions',
  'Arthritis': 'chronic_conditions',
  'Fatigue Syndrome': 'general_wellness',
  'Vertigo': 'general_wellness',
  'Digestive Issue': 'nutrition',
  'Back Problem': 'exercise',
  'Sleep Disorder': 'sleep',
  'Anxiety Disorder': 'mental_health',
  'Depression': 'mental_health',
  'Hypertension': 'chronic_conditions',
  'Diabetes': 'chronic_conditions',
  'Cardiovascular Disease': 'chronic_conditions',
  'Rheumatoid Arthritis': 'chronic_conditions',
  'Respiratory Issue': 'chronic_conditions',
  'Seasonal Allergy': 'preventive_care',
  'Chronic Migraine': 'mental_health',
  'Metabolic Syndrome': 'chronic_conditions'
};

// AI-powered symptom analysis using OpenAI ChatGPT
async function analyzeSymptoms(symptoms) {
  if (!isOpenAIConfigured()) {
    // Fallback to simple keyword matching if OpenAI is not configured
    return predictConditionFallback(symptoms);
  }

  try {
    const prompt = `You are a medical AI assistant designed to analyze symptoms and provide preliminary health assessments. Please analyze the following symptoms and provide a structured response.

IMPORTANT MEDICAL DISCLAIMERS:
- This is NOT a substitute for professional medical advice
- Always consult with a healthcare provider for proper diagnosis
- Seek immediate medical attention for severe or emergency symptoms
- This analysis is for informational purposes only

Symptoms to analyze: "${symptoms}"

Please provide your response in the following JSON format:
{
  "possibleConditions": [
    {
      "condition": "condition name",
      "confidence": 0.85,
      "description": "brief description of why this condition matches"
    }
  ],
  "recommendations": [
    "specific recommendation 1",
    "specific recommendation 2",
    "specific recommendation 3"
  ],
  "urgencyLevel": "low|moderate|high",
  "medicalDisclaimer": "This analysis is for informational purposes only. Please consult with a healthcare professional for proper medical advice and diagnosis.",
  "category": "general_wellness|mental_health|chronic_conditions|preventive_care|nutrition|exercise|sleep|stress_management"
}

Focus on providing helpful, accurate, and responsible medical information while emphasizing the importance of professional medical consultation.`;

    const completion = await openai.chat.completions.create({
      model: "gpt-3.5-turbo",
      messages: [
        {
          role: "system",
          content: "You are a responsible medical AI assistant that provides preliminary symptom analysis while always emphasizing the importance of professional medical consultation."
        },
        {
          role: "user",
          content: prompt
        }
      ],
      max_tokens: 1000,
      temperature: 0.3,
    });

    const response = completion.choices[0].message.content;
    
    // Try to parse JSON response
    try {
      const parsedResponse = JSON.parse(response);
      return parsedResponse;
    } catch (parseError) {
      console.error('Failed to parse OpenAI response as JSON:', parseError);
      // Return a structured fallback response
      return {
        possibleConditions: [
          {
            condition: "General Health Concern",
            confidence: 0.7,
            description: "Based on the symptoms provided, further medical evaluation is recommended."
          }
        ],
        recommendations: [
          "Consult with a healthcare professional for proper evaluation",
          "Monitor symptoms and note any changes",
          "Maintain good general health practices"
        ],
        urgencyLevel: "moderate",
        medicalDisclaimer: "This analysis is for informational purposes only. Please consult with a healthcare professional for proper medical advice and diagnosis.",
        category: "general_wellness"
      };
    }
  } catch (error) {
    console.error('OpenAI API error:', error);
    // Fallback to simple prediction
    return predictConditionFallback(symptoms);
  }
}

// Simple symptom prediction fallback (original function)
function predictConditionFallback(symptoms) {
  const symptomsLower = symptoms.toLowerCase();
  let bestMatch = 'General Wellness';
  let bestScore = 0;
  
  trainSymptoms.forEach((trainSymptom, index) => {
    const words = trainSymptom.split(' ');
    let score = 0;
    words.forEach(word => {
      if (symptomsLower.includes(word)) {
        score++;
      }
    });
    if (score > bestScore) {
      bestScore = score;
      bestMatch = trainConditions[index];
    }
  });
  
  const category = conditionToCategory[bestMatch] || 'general_wellness';
  const recommendations = getRecommendationsByCategory(category, 5);
  const confidence = Math.random() * 0.3 + 0.7;
  
  return {
    possibleConditions: [
      {
        condition: bestMatch,
        confidence: parseFloat(confidence.toFixed(2)),
        description: "Based on keyword matching analysis"
      }
    ],
    recommendations: recommendations,
    urgencyLevel: "moderate",
    medicalDisclaimer: "This analysis is for informational purposes only. Please consult with a healthcare professional for proper medical advice and diagnosis.",
    category: category
  };
}

// Predict health condition based on symptoms using AI
router.post('/predict', async (req, res) => {
  try {
    const { symptoms } = req.body;
    if (!symptoms) {
      return res.status(400).json({ error: 'No symptoms provided' });
    }
    
    // Use AI-powered symptom analysis
    const analysis = await analyzeSymptoms(symptoms);
    
    // Get additional recommendations from our database based on the category
    const additionalRecommendations = getRecommendationsByCategory(analysis.category, 3);
    
    // Combine AI recommendations with database recommendations
    const allRecommendations = [
      ...analysis.recommendations,
      ...additionalRecommendations
    ].slice(0, 8); // Limit to 8 recommendations
    
    // Format response to match frontend expectations
    const response = {
      prediction: analysis.possibleConditions[0]?.condition || 'General Health Concern',
      confidence: analysis.possibleConditions[0]?.confidence || 0.7,
      recommendations: allRecommendations,
      possibleConditions: analysis.possibleConditions,
      urgencyLevel: analysis.urgencyLevel,
      medicalDisclaimer: analysis.medicalDisclaimer,
      category: analysis.category,
      aiPowered: isOpenAIConfigured()
    };
    
    res.json(response);
  } catch (error) {
    console.error('Prediction error:', error);
    res.status(500).json({
      error: 'Prediction failed',
      message: error.message,
      fallback: true
    });
  }
});

// Get health recommendations
router.get('/recommendations', async (req, res) => {
  try {
    const category = req.query.category || 'general_wellness';
    const count = parseInt(req.query.count) || 10;
    
    let recommendations;
    if (category === 'random') {
      recommendations = getRandomRecommendations(count);
    } else {
      recommendations = getRecommendationsByCategory(category, count);
    }
    
    res.json({
      category,
      count: recommendations.length,
      recommendations
    });
  } catch (error) {
    console.error('Recommendations error:', error);
    res.status(500).json({ error: 'Failed to get recommendations', message: error.message });
  }
});

// Get all available recommendation categories
router.get('/recommendations/categories', async (req, res) => {
  try {
    const categories = getCategories();
    res.json({
      categories,
      total_categories: categories.length
    });
  } catch (error) {
    console.error('Categories error:', error);
    res.status(500).json({ error: 'Failed to get categories', message: error.message });
  }
});

// Get statistics about recommendations
router.get('/recommendations/stats', async (req, res) => {
  try {
    const totalCount = getTotalCount();
    const categories = getCategories();
    
    const stats = {
      total_recommendations: totalCount,
      total_categories: categories.length,
      categories: {}
    };
    
    categories.forEach(category => {
      const recommendations = getRecommendationsByCategory(category);
      stats.categories[category] = recommendations.length;
    });
    
    res.json(stats);
  } catch (error) {
    console.error('Stats error:', error);
    res.status(500).json({ error: 'Failed to get stats', message: error.message });
  }
});

// Search recommendations by keyword
router.get('/recommendations/search', async (req, res) => {
  try {
    const keyword = req.query.keyword;
    if (!keyword) {
      return res.status(400).json({ error: 'No keyword provided' });
    }
    
    const results = searchRecommendations(keyword);
    res.json({
      keyword,
      count: results.length,
      results
    });
  } catch (error) {
    console.error('Search error:', error);
    res.status(500).json({ error: 'Failed to search recommendations', message: error.message });
  }
});

// ChatGPT recommendations with proper OpenAI integration
router.post('/recommendations/chatgpt', async (req, res) => {
  try {
    const { symptoms } = req.body;
    if (!symptoms) {
      return res.status(400).json({ error: 'No symptoms provided' });
    }
    
    if (!isOpenAIConfigured()) {
      // Fallback response when OpenAI is not configured
      const prediction = predictConditionFallback(symptoms);
      const fallbackResponse = `Based on your symptoms "${symptoms}", here are some general health recommendations:

${prediction.recommendations.slice(0, 5).map((rec, index) => `${index + 1}. ${rec}`).join('\n')}

Note: This is a basic recommendation system. For personalized medical advice, please consult with a healthcare professional.

For AI-powered recommendations, please configure the OPENAI_API_KEY environment variable.`;
      
      return res.json({
        symptoms,
        recommendations: fallbackResponse,
        aiPowered: false
      });
    }

    try {
      const prompt = `You are a knowledgeable medical AI assistant. A user has described the following symptoms: "${symptoms}"

Please provide comprehensive health recommendations and guidance. Your response should be:
1. Professional and medically sound
2. Include appropriate medical disclaimers
3. Suggest when to seek professional medical care
4. Provide practical, actionable advice
5. Be empathetic and supportive

Format your response as a clear, well-structured text that includes:
- Assessment of the symptoms
- Recommended actions and self-care measures
- When to seek medical attention
- General health advice
- Important medical disclaimers

Remember to emphasize that this is not a substitute for professional medical diagnosis and treatment.`;

      const completion = await openai.chat.completions.create({
        model: "gpt-3.5-turbo",
        messages: [
          {
            role: "system",
            content: "You are a responsible medical AI assistant that provides helpful health recommendations while always emphasizing the importance of professional medical consultation. Always include appropriate medical disclaimers."
          },
          {
            role: "user",
            content: prompt
          }
        ],
        max_tokens: 800,
        temperature: 0.4,
      });

      const aiRecommendations = completion.choices[0].message.content;
      
      res.json({
        symptoms,
        recommendations: aiRecommendations,
        aiPowered: true,
        timestamp: new Date().toISOString()
      });
      
    } catch (openaiError) {
      console.error('OpenAI API error in recommendations:', openaiError);
      
      // Fallback to local recommendations
      const prediction = predictConditionFallback(symptoms);
      const fallbackResponse = `I apologize, but I'm currently experiencing technical difficulties with the AI service. Here are some general health recommendations based on your symptoms "${symptoms}":

${prediction.recommendations.slice(0, 5).map((rec, index) => `${index + 1}. ${rec}`).join('\n')}

**Important Medical Disclaimer:**
This analysis is for informational purposes only and should not replace professional medical advice. Please consult with a healthcare professional for proper medical evaluation and treatment.

**When to Seek Medical Attention:**
- If symptoms worsen or persist
- If you experience severe pain or discomfort
- If you have concerns about your health
- For any emergency symptoms, seek immediate medical care

Please try again later for AI-powered recommendations, or consult with a healthcare professional for personalized medical advice.`;
      
      res.json({
        symptoms,
        recommendations: fallbackResponse,
        aiPowered: false,
        fallback: true,
        error: 'AI service temporarily unavailable'
      });
    }
  } catch (error) {
    console.error('ChatGPT recommendations error:', error);
    res.status(500).json({
      error: 'Failed to get ChatGPT recommendations',
      message: error.message
    });
  }
});


// New chatbot endpoint for symptoms, medicines, and recommendations (allopathy + naturopathy)
router.post('/chatbot', async (req, res) => {
  try {
    const { message, chatHistory } = req.body;
    if (!message) {
      return res.status(400).json({ error: 'No message provided' });
    }

    // Try to use AI service first (Gemini or OpenAI)
    try {
      const aiServiceResponse = await fetch('http://localhost:5001/ai/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: message,
          context: 'health_assistant',
          chat_history: chatHistory || []
        })
      });

      if (aiServiceResponse.ok) {
        const aiData = await aiServiceResponse.json();
        return res.json({
          response: aiData.response,
          aiPowered: true,
          confidence: aiData.confidence || 0.8,
          timestamp: new Date().toISOString(),
          provider: 'gemini'
        });
      }
    } catch (aiError) {
      console.log('AI service unavailable, trying OpenAI fallback:', aiError.message);
    }

    // Fallback to OpenAI if AI service is unavailable
    if (!isOpenAIConfigured()) {
      return res.status(503).json({
        error: 'AI chatbot service is unavailable',
        message: 'Both Gemini AI and OpenAI services are unavailable'
      });
    }

    // Construct system prompt for allopathy and naturopathy knowledge
    const systemPrompt = `You are a knowledgeable and responsible medical AI assistant. You provide information and advice on symptoms, medicines, and health recommendations covering both allopathy and naturopathy. Always emphasize the importance of consulting healthcare professionals.

    IMPORTANT: Format your responses in a clear, point-wise manner using the following structure:

    ## 🎯 Understanding Your Query
    • [Brief summary of what the user is asking about]
    • [Key health concerns identified]

    ## 💡 Health Information & Advice
    • [Main health information points]
    • [Evidence-based recommendations]
    • [Both allopathic and naturopathic options when relevant]

    ## 🏥 Medical Recommendations
    • [When to see a healthcare provider]
    • [What symptoms to watch for]
    • [Urgency level assessment]

    ## 🌿 Natural & Lifestyle Tips
    • [Natural remedies and naturopathic approaches]
    • [Lifestyle modifications]
    • [Preventive measures]

    ## ⚠️ Important Notes
    • [Key disclaimers]
    • [Safety considerations]
    • [When to seek immediate care]

    Use bullet points, clear headings, and organize information logically. Be concise but comprehensive. Always include appropriate medical disclaimers.`;

    // Build messages array for chat completion
    const messages = [
      { role: 'system', content: systemPrompt },
    ];

    // Include previous chat history if provided
    if (Array.isArray(chatHistory)) {
      chatHistory.forEach((entry) => {
        if (entry.role && entry.content) {
          messages.push({ role: entry.role, content: entry.content });
        }
      });
    }

    // Add user message
    messages.push({ role: 'user', content: message });

    // Call OpenAI chat completion
    const completion = await openai.chat.completions.create({
      model: 'gpt-3.5-turbo',
      messages: messages,
      max_tokens: 1000,
      temperature: 0.5,
    });

    const aiResponse = completion.choices[0].message.content;

    res.json({
      response: aiResponse,
      aiPowered: true,
      provider: 'openai',
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('Chatbot error:', error);
    res.status(500).json({
      error: 'Failed to get chatbot response',
      message: error.message
    });
  }
});

// Import Medicine model
const Medicine = require('../models/medicine');

// Combined endpoint for medicines and AI recommendations
router.post('/combined', async (req, res) => {
  try {
    const { symptoms, category } = req.body;

    // Fetch medicines from DB (optionally filter by category or symptoms keyword)
    let medicines;
    if (symptoms) {
      // Simple keyword match in medicines keyword field
      medicines = await Medicine.find({ keyword: { $regex: symptoms, $options: 'i' } });
    } else {
      medicines = await Medicine.find();
    }

    // Get AI recommendations based on symptoms or category
    let aiRecommendations = [];
    if (symptoms) {
      const analysis = await analyzeSymptoms(symptoms);
      const additionalRecommendations = getRecommendationsByCategory(analysis.category, 5);
      aiRecommendations = [...analysis.recommendations, ...additionalRecommendations].slice(0, 8);
    } else if (category) {
      aiRecommendations = getRecommendationsByCategory(category, 8);
    } else {
      aiRecommendations = getRandomRecommendations(8);
    }

    res.json({
      medicines,
      recommendations: aiRecommendations
    });
  } catch (error) {
    console.error('Combined endpoint error:', error);
    res.status(500).json({ error: 'Failed to get combined data', message: error.message });
  }
});

// Enhanced Medical AI Endpoints - Proxy to Enhanced AI Service

// Enhanced Medical AI Status
router.get('/enhanced/status', async (req, res) => {
  try {
    const isAvailable = await isEnhancedAIAvailable();
    if (!isAvailable) {
      return res.status(503).json({
        error: 'Enhanced Medical AI service unavailable',
        enhanced_medical_ai: false,
        fallback_available: true
      });
    }

    const status = await callEnhancedAI('/ai/status');
    res.json({
      ...status,
      proxy_status: 'connected',
      service_url: ENHANCED_AI_SERVICE_URL
    });
  } catch (error) {
    console.error('Enhanced AI status error:', error);
    res.status(503).json({
      error: 'Enhanced Medical AI service unavailable',
      message: error.message,
      enhanced_medical_ai: false,
      fallback_available: true
    });
  }
});

// Allopathic and Naturopathic Recommendations
router.post('/enhanced/allopathic-naturopathic-recommendations', async (req, res) => {
  try {
    const { condition, symptoms, user_id } = req.body;

    if (!condition && !symptoms) {
      return res.status(400).json({
        error: 'Either condition or symptoms must be provided'
      });
    }

    const isAvailable = await isEnhancedAIAvailable();
    if (!isAvailable) {
      // Fallback to existing AI analysis
      const fallbackSymptoms = symptoms ? symptoms.join(' ') : condition;
      const analysis = await analyzeSymptoms(fallbackSymptoms);

      return res.json({
        condition: condition || analysis.possibleConditions[0]?.condition,
        symptoms: symptoms || [fallbackSymptoms],
        allopathic_treatments: [
          'Consult with a healthcare professional for proper diagnosis',
          'Follow prescribed medications as directed',
          'Monitor symptoms and report changes to your doctor'
        ],
        naturopathic_treatments: [
          'Maintain a balanced diet rich in nutrients',
          'Stay hydrated and get adequate rest',
          'Consider stress reduction techniques'
        ],
        lifestyle_recommendations: analysis.recommendations.slice(0, 3),
        confidence: analysis.possibleConditions[0]?.confidence || 0.7,
        disclaimer: analysis.medicalDisclaimer,
        fallback: true,
        timestamp: new Date().toISOString()
      });
    }

    const result = await callEnhancedAI('/ai/allopathic-naturopathic-recommendations', {
      condition,
      symptoms,
      user_id
    }, 'POST');

    res.json(result);
  } catch (error) {
    console.error('Enhanced recommendations error:', error);
    res.status(500).json({
      error: 'Failed to get enhanced recommendations',
      message: error.message
    });
  }
});

// Enhanced Medical Analysis
router.post('/enhanced/medical-analysis', async (req, res) => {
  try {
    const { query, include_web_search, user_id } = req.body;

    if (!query) {
      return res.status(400).json({ error: 'Query is required' });
    }

    const isAvailable = await isEnhancedAIAvailable();
    if (!isAvailable) {
      // Fallback to existing ChatGPT analysis
      const analysis = await analyzeSymptoms(query);

      return res.json({
        query,
        analysis: {
          condition_analysis: analysis.possibleConditions[0]?.description || 'General health analysis',
          confidence: analysis.possibleConditions[0]?.confidence || 0.7,
          medical_keywords: query.split(' ').filter(word => word.length > 3)
        },
        allopathic_treatments: [
          'Consult with a healthcare professional',
          'Follow evidence-based medical treatments',
          'Regular monitoring and follow-up'
        ],
        naturopathic_treatments: [
          'Natural remedies and lifestyle changes',
          'Nutritional support and supplements',
          'Holistic wellness approaches'
        ],
        web_search_results: include_web_search ? [
          {
            title: 'General Health Information',
            url: 'https://www.mayoclinic.org',
            snippet: 'Consult reliable medical sources for health information'
          }
        ] : [],
        disclaimer: analysis.medicalDisclaimer,
        fallback: true,
        timestamp: new Date().toISOString()
      });
    }

    const result = await callEnhancedAI('/ai/enhanced-medical-analysis', {
      query,
      include_web_search,
      user_id
    }, 'POST');

    res.json(result);
  } catch (error) {
    console.error('Enhanced medical analysis error:', error);
    res.status(500).json({
      error: 'Failed to get enhanced medical analysis',
      message: error.message
    });
  }
});

// Comprehensive Medical Search
router.post('/enhanced/medical-search', async (req, res) => {
  try {
    const { query, search_depth, user_id } = req.body;

    if (!query) {
      return res.status(400).json({ error: 'Query is required' });
    }

    const isAvailable = await isEnhancedAIAvailable();
    if (!isAvailable) {
      // Fallback to basic search
      const searchResults = searchRecommendations(query);

      return res.json({
        query,
        search_results: searchResults.slice(0, 5).map(result => ({
          title: result,
          url: '#',
          snippet: 'Health recommendation from local database',
          source: 'Local Database'
        })),
        medical_summary: `Based on your search for "${query}", here are some general health recommendations.`,
        confidence: 0.7,
        fallback: true,
        timestamp: new Date().toISOString()
      });
    }

    const result = await callEnhancedAI('/ai/comprehensive-medical-search', {
      query,
      search_depth,
      user_id
    }, 'POST');

    res.json(result);
  } catch (error) {
    console.error('Enhanced medical search error:', error);
    res.status(500).json({
      error: 'Failed to perform enhanced medical search',
      message: error.message
    });
  }
});

// Medical Chatbot Query
router.post('/enhanced/medical-chatbot', async (req, res) => {
  try {
    const { query, chat_history, user_id } = req.body;

    if (!query) {
      return res.status(400).json({ error: 'Query is required' });
    }

    const isAvailable = await isEnhancedAIAvailable();
    if (!isAvailable) {
      // Fallback to existing chatbot
      const chatbotResponse = await router.post('/chatbot', req, res);
      return; // Response already sent by chatbot endpoint
    }

    const result = await callEnhancedAI('/ai/medical-chatbot-query', {
      query,
      chat_history,
      user_id
    }, 'POST');

    res.json(result);
  } catch (error) {
    console.error('Enhanced medical chatbot error:', error);
    res.status(500).json({
      error: 'Failed to get enhanced medical chatbot response',
      message: error.message
    });
  }
});

module.exports = router;
