import jwt from 'jsonwebtoken';

// Verifies Firebase Auth ID tokens by checking their signature against
// Google's publicly published certificates - no service account credentials
// needed. Same approach used by the Firebase Admin SDK internally.
// https://firebase.google.com/docs/auth/admin/verify-id-tokens#verify_id_tokens_using_a_third-party_jwt_library

const CERTS_URL = 'https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com';
const DEFAULT_CACHE_MS = 60 * 60 * 1000;

let certsCache = { certs: null, expiresAt: 0 };

async function getGoogleCerts() {
    if (certsCache.certs && Date.now() < certsCache.expiresAt) {
        return certsCache.certs;
    }
    const res = await fetch(CERTS_URL);
    if (!res.ok) {
        throw new Error(`Failed to fetch Google public certs: ${res.status}`);
    }
    const certs = await res.json();
    const cacheControl = res.headers.get('cache-control') || '';
    const maxAgeMatch = cacheControl.match(/max-age=(\d+)/);
    const maxAgeMs = maxAgeMatch ? Number(maxAgeMatch[1]) * 1000 : DEFAULT_CACHE_MS;
    certsCache = { certs, expiresAt: Date.now() + maxAgeMs };
    return certs;
}

export async function verifyFirebaseIdToken(token, projectId) {
    if (!token) throw new Error('Token missing');
    if (!projectId) throw new Error('FIREBASE_PROJECT_ID is not configured on the server');

    const decoded = jwt.decode(token, { complete: true });
    const kid = decoded?.header?.kid;
    if (!kid) throw new Error('Invalid token header');

    const certs = await getGoogleCerts();
    const cert = certs[kid];
    if (!cert) throw new Error('Unknown signing key');

    const payload = jwt.verify(token, cert, {
        algorithms: ['RS256'],
        audience: projectId,
        issuer: `https://securetoken.google.com/${projectId}`,
    });

    if (!payload.sub) throw new Error('Token missing subject claim');
    return payload;
}
