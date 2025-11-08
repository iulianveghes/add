# Google Tag Manager Configuration Guide

This guide will walk you through setting up Google Tag Manager (GTM) and Google Analytics 4 (GA4) to work with the GTM DataLayer for WooCommerce plugin.

## Table of Contents

1. [Creating a GTM Account and Container](#creating-a-gtm-account-and-container)
2. [Setting up GA4 in Google Analytics](#setting-up-ga4-in-google-analytics)
3. [Configuring GA4 in GTM](#configuring-ga4-in-gtm)
4. [Setting up Ecommerce Events](#setting-up-ecommerce-events)
5. [Testing Your Configuration](#testing-your-configuration)
6. [Advanced Configuration](#advanced-configuration)

## Creating a GTM Account and Container

### Step 1: Create GTM Account

1. Go to [Google Tag Manager](https://tagmanager.google.com/)
2. Click "Create Account"
3. Enter your account details:
   - **Account Name**: Your company/website name
   - **Country**: Your country
4. Click "Continue"

### Step 2: Create Container

1. Enter container details:
   - **Container Name**: Your website URL (e.g., www.yoursite.com)
   - **Target Platform**: Select "Web"
2. Click "Create"
3. Accept the Terms of Service
4. **Copy your Container ID** (format: GTM-XXXXXX)

### Step 3: Install in WordPress

1. Go to WordPress Admin → GTM DataLayer
2. Paste your Container ID in the "GTM Container ID" field
3. Save settings

**Note**: The plugin automatically installs the GTM code. You don't need to manually add it to your theme.

## Setting up GA4 in Google Analytics

### Step 1: Create GA4 Property

1. Go to [Google Analytics](https://analytics.google.com/)
2. Click "Admin" (gear icon in bottom left)
3. In the Account column, select or create an account
4. In the Property column, click "Create Property"
5. Enter property details:
   - **Property Name**: Your website name
   - **Reporting Time Zone**: Your timezone
   - **Currency**: Your currency
6. Click "Next"

### Step 2: Set Up Data Stream

1. Choose platform: "Web"
2. Enter your website details:
   - **Website URL**: https://www.yoursite.com
   - **Stream Name**: Your website name
3. Click "Create Stream"

### Step 3: Get Measurement ID

1. After creating the stream, you'll see the stream details
2. **Copy your Measurement ID** (format: G-XXXXXXXXXX)
3. Keep this page open; you'll need it later

### Step 4: Enable Enhanced Measurement

1. On the stream details page, scroll to "Enhanced measurement"
2. Toggle it ON (should be on by default)
3. This enables automatic tracking of:
   - Page views
   - Scrolls
   - Outbound clicks
   - Site search
   - Video engagement
   - File downloads

## Configuring GA4 in GTM

### Step 1: Create GA4 Configuration Tag

1. Open your GTM container
2. Click "Tags" in the left menu
3. Click "New"
4. Name the tag: "GA4 - Configuration"
5. Click "Tag Configuration"
6. Choose tag type: **Google Analytics: GA4 Configuration**
7. Enter your **Measurement ID** (G-XXXXXXXXXX)
8. Click "Triggering"
9. Select "All Pages"
10. Click "Save"

### Step 2: Enable Ecommerce Events (Optional)

In the GA4 Configuration tag:
1. Expand "Fields to Set"
2. Add field:
   - **Field Name**: `send_page_view`
   - **Value**: `true`

### Step 3: Publish Container

1. Click "Submit" in the top right
2. Add version name: "Initial setup with GA4"
3. Add version description: "Added GA4 configuration tag"
4. Click "Publish"

## Setting up Ecommerce Events

The plugin automatically sends ecommerce events to the dataLayer. You need to forward these to GA4.

### Method 1: Automatic Event Forwarding (Recommended)

GA4 Configuration tag automatically captures these events:
- `view_item`
- `add_to_cart`
- `begin_checkout`
- `purchase`
- `view_item_list`
- `select_item`

**No additional configuration needed!** The events are automatically sent to GA4.

### Method 2: Manual Event Tags (Advanced)

If you want more control, create individual tags for each event:

#### Example: Purchase Event Tag

1. In GTM, create a new tag
2. Name it: "GA4 - Purchase Event"
3. Tag type: **Google Analytics: GA4 Event**
4. **Configuration Tag**: Select your GA4 Configuration tag
5. **Event Name**: `purchase`
6. Triggering:
   - Create new trigger
   - Trigger type: Custom Event
   - Event name: `purchase`
7. Save and publish

Repeat for other events: `view_item`, `add_to_cart`, etc.

## Testing Your Configuration

### Step 1: Use GTM Preview Mode

1. In GTM, click "Preview" button (top right)
2. Enter your website URL
3. Click "Connect"
4. A new tab opens with Tag Assistant
5. Browse your site and watch events fire in Tag Assistant

### Step 2: Verify Events in Tag Assistant

Check that these events fire:
- **On every page**: GA4 Configuration tag
- **Product page**: `view_item` event
- **Add to cart**: `add_to_cart` event
- **Checkout**: `begin_checkout` event
- **Thank you page**: `purchase` event

### Step 3: Check GA4 Real-Time Reports

1. Go to Google Analytics
2. Navigate to Reports → Realtime
3. Browse your site
4. Verify events appear in real-time

### Step 4: Debug Mode in Plugin

1. Enable debug mode in plugin settings
2. Open browser console (F12)
3. Browse your site
4. Verify dataLayer pushes appear in console

## Advanced Configuration

### Custom Dimensions

Add custom data to all events:

1. In GA4 Configuration tag, expand "User Properties"
2. Add properties:
   - **Property Name**: `user_type`
   - **Value**: `{{User Type Variable}}`

### Ecommerce Data Layer Variables

Create variables to capture ecommerce data:

1. Click "Variables" → "New"
2. Variable type: **Data Layer Variable**
3. Data Layer Variable Name: `ecommerce.transaction_id`
4. Use in tags as needed

### Enhanced Conversion Tracking

For better attribution:

1. In GA4 Configuration tag
2. Enable "Enable Enhanced Conversions"
3. Map user data:
   - Email: `{{DLV - User Email}}`
   - Phone: `{{DLV - User Phone}}`

**Important**: Only if you have user consent!

### Cross-Domain Tracking

If you have multiple domains:

1. In GA4 Configuration tag
2. Expand "Configuration Settings"
3. Add field:
   - **Field Name**: `linker`
   - **Value**: Configure domains

### Server-Side Tagging (Advanced)

For improved performance and privacy:

1. Set up Google Cloud Server
2. Configure Server Container in GTM
3. Route events through your server
4. See [Server-Side Tagging Guide](https://developers.google.com/tag-platform/tag-manager/server-side)

## Common GTM Tags to Add

### 1. Google Ads Conversion Tracking

1. Tag type: **Google Ads Conversion Tracking**
2. Conversion ID: Your Google Ads ID
3. Trigger: Purchase event

### 2. Facebook Pixel

1. Tag type: **Custom HTML**
2. Add Facebook Pixel code
3. Trigger: All Pages

### 3. Enhanced Ecommerce Views

Create variables for:
- `ecommerce.items.item_name`
- `ecommerce.items.item_id`
- `ecommerce.value`
- `ecommerce.transaction_id`

## Troubleshooting

### Tags Not Firing

1. Check GTM Preview Mode
2. Verify trigger conditions
3. Check for JavaScript errors in console
4. Ensure WooCommerce is active

### Data Not in GA4

1. Wait 24-48 hours for processing
2. Check Real-Time reports for immediate data
3. Verify Measurement ID is correct
4. Check data retention settings

### Purchase Events Not Tracking

1. Test in incognito mode (avoid cache)
2. Enable debug mode in plugin
3. Check order ID is unique
4. Verify purchase event fires in GTM Preview

### GDPR/Privacy Issues

1. Implement consent management (e.g., Cookie Consent)
2. Use GTM consent mode
3. Disable user tracking in plugin if needed
4. Hash all personal data

## Best Practices

1. **Use Naming Conventions**: Prefix tags with platform (e.g., "GA4 - ", "FB - ")
2. **Version Control**: Add descriptive version names when publishing
3. **Folder Organization**: Group related tags in folders
4. **Test Before Publishing**: Always use Preview mode
5. **Document Changes**: Add notes to each version
6. **Backup Containers**: Export container versions regularly
7. **Limit Users**: Only give access to trusted team members

## Resources

- [GTM Documentation](https://support.google.com/tagmanager)
- [GA4 Documentation](https://support.google.com/analytics/answer/10089681)
- [GA4 Ecommerce Events](https://developers.google.com/analytics/devguides/collection/ga4/ecommerce)
- [GTM Community](https://www.en.advertisercommunity.com/t5/Google-Tag-Manager/ct-p/Google-Tag-Manager)

## Getting Help

If you need assistance:

1. Check GTM Preview Mode for errors
2. Review browser console for JavaScript errors
3. Enable plugin debug mode
4. Post issues on [GitHub](https://github.com/iulianveghes/wordpress-gtm-datalayer-addon/issues)

---

**Need professional help?** Consider hiring a Google Analytics certified professional for advanced setup.
