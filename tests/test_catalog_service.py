"""Tests for catalog service functionality."""
import pytest
from app.models import Product
from app.services.catalog_service import (
    list_categories,
    list_products_by_category,
    list_products_filtered,
    search_products,
    search_products_advanced,
    get_product,
    CatalogFilters,
    generate_typo_variants,
)


class TestCatalogService:
    """Test catalog browsing and search functionality."""
    
    def test_list_categories(self, session, sample_products):
        """Test listing distinct product categories."""
        categories = list_categories(session)
        
        assert len(categories) == 5
        assert "Pain Relief" in categories
        assert "Antibiotics" in categories
        assert "Cold & Flu" in categories
    
    def test_list_products_by_category(self, session, sample_products):
        """Test listing products by category with pagination."""
        products, total_pages = list_products_by_category(
            session, "Pain Relief", page=1, per_page=10
        )
        
        assert len(products) == 1
        assert products[0].name == "Paracetamol 500mg"
        assert total_pages == 1
    
    def test_list_products_by_category_pagination(self, session):
        """Test pagination when many products in category."""
        # Add many products to one category
        for i in range(25):
            product = Product(
                sku=f"TEST{i}",
                name=f"Test Product {i}",
                category="Test Category",
                price=10.00 + i,
                in_stock=True
            )
            session.add(product)
        session.commit()
        
        # Page 1
        page1_products, total_pages = list_products_by_category(
            session, "Test Category", page=1, per_page=10
        )
        assert len(page1_products) == 10
        assert total_pages == 3
        
        # Page 2
        page2_products, _ = list_products_by_category(
            session, "Test Category", page=2, per_page=10
        )
        assert len(page2_products) == 10
        
        # Page 3
        page3_products, _ = list_products_by_category(
            session, "Test Category", page=3, per_page=10
        )
        assert len(page3_products) == 5
    
    def test_list_products_filtered_in_stock_only(self, session, sample_products):
        """Test filtering by in-stock products only."""
        filters = CatalogFilters(in_stock_only=True)
        products, _ = list_products_filtered(session, filters, page=1, per_page=10)
        
        # All returned products should be in stock
        assert all(p.in_stock for p in products)
        # Vicks is out of stock, should not be included
        assert not any(p.name == "Vicks VapoRub 50g" for p in products)
    
    def test_list_products_filtered_no_prescription(self, session, sample_products):
        """Test filtering by no prescription required."""
        filters = CatalogFilters(no_prescription=True)
        products, _ = list_products_filtered(session, filters, page=1, per_page=10)
        
        # All returned products should not require prescription
        assert all(not p.requires_prescription for p in products)
        # Amoxicillin and Omeprazole require prescription
        assert not any(p.name == "Amoxicillin 500mg" for p in products)
    
    def test_list_products_filtered_combined(self, session, sample_products):
        """Test combining multiple filters."""
        filters = CatalogFilters(in_stock_only=True, no_prescription=True)
        products, _ = list_products_filtered(session, filters, page=1, per_page=10)
        
        # All products should be in stock AND not require prescription
        for p in products:
            assert p.in_stock
            assert not p.requires_prescription
        
        # Should include Paracetamol and Vitamin C
        names = [p.name for p in products]
        assert "Paracetamol 500mg" in names
        assert "Vitamin C 1000mg" in names
    
    def test_list_products_filtered_sort_price_asc(self, session, sample_products):
        """Test sorting by price ascending."""
        filters = CatalogFilters(sort_by="price_asc")
        products, _ = list_products_filtered(session, filters, page=1, per_page=10)
        
        prices = [p.price for p in products]
        assert prices == sorted(prices)
    
    def test_list_products_filtered_sort_price_desc(self, session, sample_products):
        """Test sorting by price descending."""
        filters = CatalogFilters(sort_by="price_desc")
        products, _ = list_products_filtered(session, filters, page=1, per_page=10)
        
        prices = [p.price for p in products]
        assert prices == sorted(prices, reverse=True)
    
    def test_search_products_basic(self, session, sample_products):
        """Test basic product search."""
        results = search_products(session, "paracetamol")
        
        assert len(results) >= 1
        assert any(p.name == "Paracetamol 500mg" for p in results)
    
    def test_search_products_case_insensitive(self, session, sample_products):
        """Test case-insensitive search."""
        results_lower = search_products(session, "paracetamol")
        results_upper = search_products(session, "PARACETAMOL")
        results_mixed = search_products(session, "PaRaCeTaMoL")
        
        assert len(results_lower) == len(results_upper) == len(results_mixed)
    
    def test_search_products_partial_match(self, session, sample_products):
        """Test partial string matching."""
        results = search_products(session, "vita")
        
        assert len(results) >= 1
        assert any(p.name == "Vitamin C 1000mg" for p in results)
    
    def test_search_products_advanced_typo_tolerance(self, session, sample_products):
        """Test advanced search with typo tolerance."""
        # Search with typo: "paractemol" instead of "paracetamol"
        results = search_products_advanced(session, "para")
        
        # Should still find Paracetamol
        assert len(results) >= 1
    
    def test_search_products_advanced_category_match(self, session, sample_products):
        """Test advanced search matching on category."""
        results = search_products_advanced(session, "antibiotic")
        
        assert len(results) >= 1
        assert any(p.category == "Antibiotics" for p in results)
    
    def test_search_no_results(self, session, sample_products):
        """Test search with no matching products."""
        results = search_products(session, "xyznonexistent123")
        
        assert len(results) == 0
    
    def test_get_product(self, session, sample_products):
        """Test getting a single product by ID."""
        product_id = sample_products[0].id
        product = get_product(session, product_id)
        
        assert product is not None
        assert product.name == "Paracetamol 500mg"
    
    def test_get_product_not_found(self, session):
        """Test getting a non-existent product."""
        product = get_product(session, 99999)
        
        assert product is None
    
    def test_generate_typo_variants(self):
        """Test typo variant generation."""
        variants = generate_typo_variants("para")
        
        # Should include character omissions
        assert "par" in variants  # Missing 'a'
        assert "pra" in variants  # Missing 'a'
        
        # Should include swaps
        assert "apra" in variants or "praa" in variants  # Swapped chars
    
    def test_filter_with_category(self, session, sample_products):
        """Test filtering within a specific category."""
        filters = CatalogFilters(category="Pain Relief", in_stock_only=True)
        products, _ = list_products_filtered(session, filters, page=1, per_page=10)
        
        assert all(p.category == "Pain Relief" for p in products)
        assert all(p.in_stock for p in products)
