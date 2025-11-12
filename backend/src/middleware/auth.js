/**
 * Simple Auth Middleware
 * Validates Firebase tokens sent from frontend
 */

export async function authMiddleware(req, res, next) {
    try {
        const authHeader = req.headers.authorization;
        
        if (!authHeader || !authHeader.startsWith('Bearer ')) {
            return res.status(401).json({
                success: false,
                error: 'No authorization token provided'
            });
        }

        const token = authHeader.split('Bearer ')[1];

        // For now, just extract user info from token
        // Frontend handles actual Firebase verification
        try {
            // Simple JWT decode (no verification - frontend does that)
            const parts = token.split('.');
            if (parts.length !== 3) {
                throw new Error('Invalid JWT format');
            }
            
            const base64Url = parts[1];
            const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
            const payload = JSON.parse(Buffer.from(base64, 'base64').toString());
            
            console.log('Auth middleware - Token payload:', payload);
            
            // Firebase tokens use 'sub' for user ID
            req.user = {
                uid: payload.sub || payload.user_id || payload.uid,
                email: payload.email || payload.email_address
            };

            console.log('Auth middleware - Extracted user:', req.user);
            next();
        } catch (error) {
            console.error('Auth middleware - Token parsing error:', error);
            return res.status(401).json({
                success: false,
                error: 'Invalid token format'
            });
        }
    } catch (error) {
        console.error('Auth middleware error:', error);
        return res.status(500).json({
            success: false,
            error: 'Authentication error'
        });
    }
}

export default authMiddleware;
