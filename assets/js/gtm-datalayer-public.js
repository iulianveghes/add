/**
 * Frontend JavaScript for GTM DataLayer plugin
 */

(function($) {
    'use strict';

    // Initialize dataLayer if it doesn't exist
    window.dataLayer = window.dataLayer || [];

    // Debug logging function
    function debugLog(message, data) {
        if (gtmDataLayerConfig.debug_mode) {
            console.log('[GTM DataLayer] ' + message, data || '');
        }
    }

    $(document).ready(function() {
        debugLog('GTM DataLayer initialized');

        // Track AJAX add to cart events
        $(document.body).on('added_to_cart', function(event, fragments, cart_hash, button) {
            var productId = button.data('product_id');
            var quantity = button.data('quantity') || 1;

            debugLog('AJAX Add to Cart', {
                productId: productId,
                quantity: quantity
            });

            // The add_to_cart event will be pushed by the server-side code
        });

        // Track remove from cart
        $(document.body).on('removed_from_cart', function(event, fragments, cart_hash, button) {
            debugLog('Removed from cart');

            window.dataLayer.push({
                'event': 'remove_from_cart',
                'ecommerce': {
                    'remove': {
                        'actionField': {},
                        'products': []
                    }
                }
            });
        });

        // Track product clicks in listings
        $('.products .product a').on('click', function() {
            var productName = $(this).closest('.product').find('.woocommerce-loop-product__title').text();

            debugLog('Product clicked', {
                productName: productName
            });

            window.dataLayer.push({
                'event': 'select_item',
                'ecommerce': {
                    'items': [{
                        'item_name': productName
                    }]
                }
            });
        });

        // Track search
        var searchQuery = new URLSearchParams(window.location.search).get('s');
        if (searchQuery) {
            debugLog('Search performed', {
                query: searchQuery
            });

            window.dataLayer.push({
                'event': 'search',
                'search_term': searchQuery
            });
        }

        // Track newsletter signups (if form exists)
        $('form.newsletter-form, form.mc4wp-form').on('submit', function() {
            debugLog('Newsletter signup');

            window.dataLayer.push({
                'event': 'newsletter_signup'
            });
        });

        // Custom event tracker for developers
        window.gtmDataLayerPush = function(eventName, eventData) {
            var data = {
                'event': eventName
            };

            if (eventData) {
                $.extend(data, eventData);
            }

            debugLog('Custom event: ' + eventName, data);
            window.dataLayer.push(data);
        };

        debugLog('All event listeners attached');
    });

})(jQuery);
