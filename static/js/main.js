// Main JS functionality

// For Billing Page: calculate row total based on price and quantity
function calculateRowTotal(selectElement) {
    const row = selectElement.closest('.medicine-row');
    const price = row.querySelector('.medicine-select').options[row.querySelector('.medicine-select').selectedIndex].dataset.price || 0;
    const quantity = row.querySelector('.quantity-input').value || 0;
    const total = parseFloat(price) * parseInt(quantity);
    
    row.querySelector('.item-total').textContent = '$' + total.toFixed(2);
    calculateGrandTotal();
}

function calculateGrandTotal() {
    let grandTotal = 0;
    document.querySelectorAll('.item-total').forEach(function(element) {
        let val = element.textContent.replace('$', '');
        if(!isNaN(parseFloat(val))) {
            grandTotal += parseFloat(val);
        }
    });
    
    const grandTotalElement = document.getElementById('grand-total');
    if(grandTotalElement) {
        grandTotalElement.textContent = '$' + grandTotal.toFixed(2);
    }
}

// Add new row in billing
document.addEventListener('DOMContentLoaded', function() {
    const addRowBtn = document.getElementById('add-medicine-row');
    if(addRowBtn) {
        addRowBtn.addEventListener('click', function() {
            const container = document.getElementById('medicine-rows-container');
            const firstRow = container.querySelector('.medicine-row');
            const newRow = firstRow.cloneNode(true);
            
            // Reset values
            newRow.querySelector('.medicine-select').selectedIndex = 0;
            newRow.querySelector('.quantity-input').value = 1;
            newRow.querySelector('.item-total').textContent = '$0.00';
            
            // Add remove button if not exists
            if(!newRow.querySelector('.remove-row')) {
                const removeCol = document.createElement('div');
                removeCol.className = 'col-md-2 d-flex align-items-end';
                removeCol.innerHTML = '<button type="button" class="btn btn-danger remove-row w-100"><i class="fas fa-trash"></i></button>';
                newRow.appendChild(removeCol);
            }
            
            container.appendChild(newRow);
            
            // Attach event listener to new remove button
            newRow.querySelector('.remove-row').addEventListener('click', function() {
                if(document.querySelectorAll('.medicine-row').length > 1) {
                    newRow.remove();
                    calculateGrandTotal();
                }
            });
        });
    }
    
    // Attach remove event to existing dynamic rows (delegation)
    const container = document.getElementById('medicine-rows-container');
    if(container) {
        container.addEventListener('click', function(e) {
            if(e.target.closest('.remove-row')) {
                if(document.querySelectorAll('.medicine-row').length > 1) {
                    e.target.closest('.medicine-row').remove();
                    calculateGrandTotal();
                }
            }
        });
    }
});
