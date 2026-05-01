/** Known merchant display names mapped from email domains. */
const merchantNames: Record<string, string> = {
	'amazon.com': 'Amazon',
	'apple.com': 'Apple',
	'google.com': 'Google',
	'paypal.com': 'PayPal',
	'stripe.com': 'Stripe',
	'shopify.com': 'Shopify',
	'uber.com': 'Uber',
	'ubereats.com': 'Uber Eats',
	'doordash.com': 'DoorDash',
	'grubhub.com': 'Grubhub',
	'instacart.com': 'Instacart',
	'walmart.com': 'Walmart',
	'target.com': 'Target',
	'bestbuy.com': 'Best Buy',
	'homedepot.com': 'Home Depot',
	'lowes.com': "Lowe's",
	'costco.com': 'Costco',
	'netflix.com': 'Netflix',
	'spotify.com': 'Spotify',
	'hulu.com': 'Hulu',
	'intuit.com': 'QuickBooks',
	'squareup.com': 'Square',
	'venmo.com': 'Venmo',
	'cashapp.com': 'Cash App',
	'airbnb.com': 'Airbnb',
	'lyft.com': 'Lyft',
	'etsy.com': 'Etsy',
	'ebay.com': 'eBay',
	'aliexpress.com': 'AliExpress',
	'wish.com': 'Wish',
	'steampowered.com': 'Steam',
	'playstation.com': 'PlayStation',
	'xbox.com': 'Xbox',
	'microsoft.com': 'Microsoft',
	'adobe.com': 'Adobe',
	'zoom.us': 'Zoom',
	'dropbox.com': 'Dropbox',
	'github.com': 'GitHub',
	'digitalocean.com': 'DigitalOcean',
	'aws.amazon.com': 'AWS',
	'heroku.com': 'Heroku',
	'vercel.com': 'Vercel',
	'netlify.com': 'Netlify'
};

export function extractMerchant(email: string): { name: string; domain: string } {
	const domainMatch = email.match(/@([^@]+)$/);
	const fullDomain = domainMatch ? domainMatch[1].toLowerCase() : email;

	for (const [domain, name] of Object.entries(merchantNames)) {
		if (fullDomain.includes(domain)) return { name, domain: fullDomain };
	}

	const baseDomain = fullDomain.split('.')[0] ?? 'Unknown';
	const capitalizedName = baseDomain.charAt(0).toUpperCase() + baseDomain.slice(1);
	return { name: capitalizedName, domain: fullDomain };
}

export function extractAmount(text: string): number | null {
	const amountMatch = text.match(/\$([\d,]+\.?\d*)/);
	if (!amountMatch) return null;

	const amount = parseFloat(amountMatch[1].replace(/,/g, ''));
	return !isNaN(amount) && amount > 0 ? amount : null;
}
