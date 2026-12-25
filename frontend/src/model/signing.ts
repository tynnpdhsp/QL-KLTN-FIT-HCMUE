export interface Signing {
  code: string;
  expires_at: string;
}

export interface Signer {
  name: string;
  subject: string;
}

export function signingUrl({ code }: Signing): string {
  return new URL(`${import.meta.env.BASE_URL}sign/${code}`, location.origin).href;
}
