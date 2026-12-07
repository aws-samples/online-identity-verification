import { fetchAuthSession } from 'aws-amplify/auth';

/*
 * Calls the backend API with the signed-in user's Cognito ID token.
 * API Gateway rejects requests without a valid token.
 */
export async function authFetch(endpoint, path, options = {}) {
  const { tokens } = await fetchAuthSession();
  const idToken = tokens?.idToken?.toString();
  return fetch(endpoint + path, {
    ...options,
    headers: { ...(options.headers || {}), Authorization: idToken },
  });
}
