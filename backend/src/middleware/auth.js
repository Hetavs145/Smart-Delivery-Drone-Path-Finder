/**
 * Auth Middleware
 * Verifies Firebase ID tokens sent from the frontend. No fallback: a token
 * that fails signature verification is always rejected.
 */
import { verifyFirebaseIdToken } from './verifyFirebaseToken.js';

const FIREBASE_PROJECT_ID = process.env.FIREBASE_PROJECT_ID;

export async function authMiddleware(req, res, next) {
    const authHeader = req.headers.authorization;

    if (!authHeader || !authHeader.startsWith('Bearer ')) {
        return res.status(401).json({
            success: false,
            error: 'No authorization token provided'
        });
    }

    const token = authHeader.split('Bearer ')[1];

    try {
        const payload = await verifyFirebaseIdToken(token, FIREBASE_PROJECT_ID);
        req.user = {
            uid: payload.sub,
            email: payload.email
        };
        next();
    } catch (error) {
        console.error('Auth middleware - token verification failed:', error.message);
        return res.status(401).json({
            success: false,
            error: 'Invalid or expired authentication token'
        });
    }
}

export default authMiddleware;
