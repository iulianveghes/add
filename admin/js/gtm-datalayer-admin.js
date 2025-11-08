/**
 * Admin JavaScript for GTM DataLayer plugin
 */

(function($) {
    'use strict';

    $(document).ready(function() {
        // Validate GTM ID format
        $('input[name="gtm_datalayer_options[gtm_id]"]').on('blur', function() {
            var gtmId = $(this).val().trim();
            if (gtmId && !gtmId.match(/^GTM-[A-Z0-9]+$/)) {
                alert('Invalid GTM Container ID format. It should be like GTM-XXXXXX');
                $(this).focus();
            }
        });

        // Validate GA4 Measurement ID format
        $('input[name="gtm_datalayer_options[ga_measurement_id]"]').on('blur', function() {
            var gaId = $(this).val().trim();
            if (gaId && !gaId.match(/^G-[A-Z0-9]+$/)) {
                alert('Invalid GA4 Measurement ID format. It should be like G-XXXXXXXXXX');
                $(this).focus();
            }
        });

        // Show warning if debug mode is enabled
        $('input[name="gtm_datalayer_options[enable_debug_mode]"]').on('change', function() {
            if ($(this).is(':checked')) {
                if (!confirm('Debug mode will log all dataLayer events to the browser console. This should only be enabled for testing. Continue?')) {
                    $(this).prop('checked', false);
                }
            }
        });
    });

})(jQuery);
