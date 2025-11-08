# GTM DataLayer for WordPress & WooCommerce

A comprehensive WordPress plugin that seamlessly integrates Google Tag Manager (GTM), automatically creates and populates the data layer, and enables easy Google Analytics 4 (GA4) configuration. Works with **WordPress-only** sites and provides **enhanced ecommerce tracking** when WooCommerce is active.

## Features

### 🚀 Automatic GTM Installation
- Automatically installs Google Tag Manager on your WordPress site
- Adds GTM container code to both `<head>` and `<body>` sections
- No manual code editing required
- Works with or without WooCommerce

### 📊 Complete Data Layer Implementation
- Automatically creates and populates the `dataLayer` object
- Basic page tracking for all WordPress sites
- Enhanced ecommerce tracking when WooCommerce is active
- User information tracking (optional)
- Site information and context

### 🌐 WordPress Tracking (Always Active)

The plugin automatically tracks:

1. **Page View** - All page views with context (home, post, page, archive, search, 404, etc.)
2. **User Data** - Login status, user roles (optional: user ID and hashed email)
3. **Site Information** - Site name, language

### 🛍️ WooCommerce Events (When WooCommerce is Active)

Additional ecommerce events tracked:

1. **Product View** (`view_item`) - When customers view product details
2. **Product Impressions** (`view_item_list`) - Products shown in listings
3. **Add to Cart** (`add_to_cart`) - Products added to cart
4. **Remove from Cart** (`remove_from_cart`) - Products removed from cart
5. **Begin Checkout** (`begin_checkout`) - Checkout process initiated
6. **Purchase** (`purchase`) - Completed transactions
7. **Product Click** (`select_item`) - Products clicked in listings
8. **Cart Data** - Real-time cart information

### 🎯 Google Analytics 4 Ready
- Built for GA4 enhanced ecommerce
- Easy configuration through admin interface
- Supports GA4 Measurement ID setup
- Works with WordPress-only or WooCommerce setups

### ⚙️ Advanced Features
- User tracking (optional, with hashed email)
- Debug mode for development
- Granular event control
- Privacy-focused (GDPR compliant)
- Conditional WooCommerce integration

## Requirements

- WordPress 5.8 or higher
- PHP 7.4 or higher
- WooCommerce 5.0 or higher (optional, for ecommerce tracking)

## Installation

### Method 1: Upload via WordPress Admin

1. Download the plugin ZIP file
2. Go to WordPress Admin → Plugins → Add New
3. Click "Upload Plugin"
4. Choose the ZIP file and click "Install Now"
5. Activate the plugin

### Method 2: Manual Installation

1. Download and extract the plugin files
2. Upload the `gtm-datalayer` folder to `/wp-content/plugins/`
3. Go to WordPress Admin → Plugins
4. Activate "GTM DataLayer for WooCommerce"

### Method 3: Git Clone

```bash
cd /wp-content/plugins/
git clone https://github.com/iulianveghes/wordpress-gtm-datalayer-addon.git gtm-datalayer
```

Then activate via WordPress admin.

## Configuration

### 1. Get Your GTM Container ID

1. Go to [Google Tag Manager](https://tagmanager.google.com/)
2. Create a new account (if you don't have one)
3. Create a new container for your website
4. Copy your Container ID (format: `GTM-XXXXXX`)

### 2. Get Your GA4 Measurement ID

1. Go to [Google Analytics](https://analytics.google.com/)
2. Create a GA4 property (if you don't have one)
3. Go to Admin → Data Streams
4. Select or create a web data stream
5. Copy your Measurement ID (format: `G-XXXXXXXXXX`)

### 3. Configure the Plugin

1. Go to WordPress Admin → GTM DataLayer
2. Enter your GTM Container ID
3. Enter your GA4 Measurement ID
4. Enable Enhanced Ecommerce (recommended)
5. Select which events to track
6. Save settings

### 4. Configure GA4 in GTM

1. Open your GTM container
2. Create a new tag: **Tag Type** → Google Analytics: GA4 Configuration
3. Enter your GA4 Measurement ID
4. Set trigger to "All Pages"
5. Save and publish the container

For detailed GTM setup instructions, see [GTM_CONFIGURATION.md](GTM_CONFIGURATION.md)

## Plugin Modes

The plugin operates in two modes automatically:

### WordPress-Only Mode

When WooCommerce is **not** installed or active:
- ✅ GTM container installation
- ✅ Basic page view tracking
- ✅ User data tracking
- ✅ Site information
- ✅ Page type detection (home, post, page, archive, search, 404)
- ❌ Ecommerce events disabled
- ❌ Cart tracking disabled

### WordPress + WooCommerce Mode

When WooCommerce **is** installed and active:
- ✅ All WordPress-only features
- ✅ Enhanced ecommerce tracking
- ✅ Product view events
- ✅ Add to cart tracking
- ✅ Checkout tracking
- ✅ Purchase tracking
- ✅ Cart data in dataLayer

**The plugin automatically detects WooCommerce and enables the appropriate features.**

## Data Layer Structure

### Page View Event (WordPress-Only Mode)

```javascript
{
  event: 'pageView',
  pageType: 'home', // home, post, page, archive, search, 404, other
  user: {
    logged_in: true,
    id: 123, // optional, if enabled
    email_hash: 'sha256hash', // optional, if enabled
    roles: ['subscriber'] // optional, if enabled
  },
  site: {
    name: 'My WordPress Site',
    language: 'en-US'
  },
  woocommerce: {
    active: false
  }
}
```

### Page View Event (WooCommerce Mode)

```javascript
{
  event: 'pageView',
  pageType: 'product', // home, post, page, product, category, cart, checkout, purchase, account, other
  user: {
    logged_in: true,
    id: 123, // optional, if enabled
    email_hash: 'sha256hash', // optional, if enabled
    roles: ['customer']
  },
  site: {
    name: 'My WooCommerce Store',
    language: 'en-US'
  },
  woocommerce: {
    active: true
  },
  cart: {
    items_count: 2,
    total: 59.99,
    currency: 'USD'
  }
}
```

### Product View Event (WooCommerce Only)

**Note:** The following ecommerce events are only available when WooCommerce is active.

```javascript
{
  event: 'view_item',
  ecommerce: {
    currency: 'USD',
    value: 29.99,
    items: [{
      item_id: 'SKU123',
      item_name: 'Product Name',
      price: 29.99,
      quantity: 1,
      item_category: 'Category Name',
      item_variant: 'Blue / Large'
    }]
  }
}
```

### Add to Cart Event (WooCommerce Only)

```javascript
{
  event: 'add_to_cart',
  ecommerce: {
    currency: 'USD',
    value: 29.99,
    items: [{
      item_id: 'SKU123',
      item_name: 'Product Name',
      price: 29.99,
      quantity: 1
    }]
  }
}
```

### Purchase Event (WooCommerce Only)

```javascript
{
  event: 'purchase',
  ecommerce: {
    transaction_id: '12345',
    affiliation: 'Your Store',
    value: 59.99,
    tax: 4.99,
    shipping: 5.00,
    currency: 'USD',
    coupon: 'SUMMER20',
    items: [{
      item_id: 'SKU123',
      item_name: 'Product Name',
      price: 29.99,
      quantity: 2,
      item_category: 'Category Name'
    }]
  }
}
```

## Settings Reference

### GTM Configuration
- **GTM Container ID**: Your Google Tag Manager container ID (GTM-XXXXXX)
- **GA4 Measurement ID**: Your Google Analytics 4 measurement ID (G-XXXXXXXXXX)

### Enhanced Ecommerce Settings
- **Enable Enhanced Ecommerce**: Enables full ecommerce tracking

### DataLayer Events
Individual toggles for each event type:
- Page View
- Product View
- Add to Cart
- Remove from Cart
- Begin Checkout
- Purchase
- Product Impression
- Product Click

### Advanced Settings
- **Track User ID**: Include user ID in data layer for logged-in users
- **Enable Debug Mode**: Log all dataLayer events to browser console

## Debug Mode

Enable debug mode to see all dataLayer events in your browser console:

1. Go to GTM DataLayer settings
2. Enable "Enable Debug Mode"
3. Save settings
4. Open your browser console (F12)
5. Browse your site and watch the console logs

## Testing Your Setup

### 1. Check GTM Installation

1. Visit your website
2. Open browser Developer Tools (F12)
3. Go to Network tab
4. Look for requests to `googletagmanager.com`

### 2. Use GTM Preview Mode

1. Open GTM container
2. Click "Preview" button
3. Enter your website URL
4. Browse your site and see events in real-time

### 3. Use Google Tag Assistant

1. Install [Tag Assistant Legacy](https://chrome.google.com/webstore/detail/tag-assistant-legacy-by-g/kejbdjndbnbjgmefkgdddjlbokphdefk)
2. Visit your website
3. Click the Tag Assistant icon
4. Check for GTM and GA4 tags

## Privacy & GDPR Compliance

- User ID tracking is disabled by default
- Email addresses are hashed (SHA-256) before being added to dataLayer
- No personal data is sent without explicit consent
- Compatible with cookie consent plugins

**Important**: If you enable user ID tracking, ensure this complies with your privacy policy and local regulations.

## Troubleshooting

### GTM Container Not Loading

1. Check that your GTM Container ID is correct (GTM-XXXXXX format)
2. Clear your site cache
3. Check for JavaScript conflicts in browser console

### Events Not Tracking

1. Enable debug mode and check browser console
2. Verify WooCommerce is active and updated
3. Check that specific events are enabled in settings
4. Use GTM Preview mode to diagnose

### Purchase Events Duplicating

The plugin prevents duplicate purchase tracking by marking orders as tracked. If you see duplicates:
1. Clear your browser cache
2. Test in incognito mode
3. Check for other tracking plugins

## Developers

### Custom Events

You can push custom events to the dataLayer:

```javascript
// From your theme or plugin
window.gtmDataLayerPush('custom_event', {
  custom_param: 'value',
  another_param: 123
});
```

### Filters & Hooks

```php
// Modify product data before sending to dataLayer
add_filter('gtm_datalayer_product_data', function($data, $product) {
    $data['custom_field'] = get_post_meta($product->get_id(), 'custom_field', true);
    return $data;
}, 10, 2);
```

### Available Hooks

- `gtm_datalayer_product_data` - Filter product data
- `gtm_datalayer_user_data` - Filter user data
- `gtm_datalayer_cart_data` - Filter cart data
- `gtm_datalayer_purchase_data` - Filter purchase data

## Support

For issues, questions, or contributions:

- **Issues**: [GitHub Issues](https://github.com/iulianveghes/wordpress-gtm-datalayer-addon/issues)
- **Documentation**: [Wiki](https://github.com/iulianveghes/wordpress-gtm-datalayer-addon/wiki)

## Changelog

### 1.0.0
- Initial release
- GTM automatic installation for all WordPress sites
- Complete data layer implementation
- WordPress-only mode with basic page tracking
- Enhanced WooCommerce event tracking (when WooCommerce is active)
- GA4 support
- Admin configuration interface with conditional WooCommerce options
- Debug mode
- Automatic WooCommerce detection and feature activation
- Privacy-focused user tracking

## License

This plugin is licensed under the GPL v2 or later.

## Credits

Developed for seamless Google Tag Manager integration with WordPress and WooCommerce.

---

**Made with ❤️ for WordPress & WooCommerce**
