document.addEventListener('DOMContentLoaded', () => {
    const profileContent = document.getElementById('profile-content');
    const transactionsBody = document.getElementById('transactions-body');
    const transactionForm = document.getElementById('transaction-form');
    const userId = 1; // Hardcoding user ID for this example

    // Function to fetch all necessary data and render the page
    function fetchAndRenderData() {
        const fetchUserData = fetch(`http://localhost:8000/api/users/${userId}`);
        const fetchTransactionsData = fetch(`http://localhost:8000/api/users/${userId}/transactions`);

        Promise.all([fetchUserData, fetchTransactionsData])
            .then(responses => Promise.all(responses.map(res => res.ok ? res.json() : Promise.reject(res.status))))
            .then(([userData, transactionsData]) => {
                // Render user profile
                profileContent.innerHTML = `
                    <p><strong>Name:</strong> ${userData.name}</p>
                    <p><strong>Email:</strong> ${userData.email}</p>
                    <p><strong>Balance:</strong> $${userData.balance.toFixed(2)}</p>
                `;

                // Render transactions table
                transactionsBody.innerHTML = ''; // Clear loading/old data
                if (transactionsData.length > 0) {
                    transactionsData.sort((a, b) => new Date(b.date) - new Date(a.date));
                    transactionsData.forEach(transaction => {
                        const row = document.createElement('tr');
                        const amountClass = transaction.amount < 0 ? 'negative' : 'positive';
                        row.innerHTML = `
                            <td>${transaction.date}</td>
                            <td>${transaction.description}</td>
                            <td class="${amountClass}">$${transaction.amount.toFixed(2)}</td>
                        `;
                        transactionsBody.appendChild(row);
                    });
                } else {
                    transactionsBody.innerHTML = '<tr><td colspan="3">No transactions found.</td></tr>';
                }
            })
            .catch(error => {
                profileContent.innerHTML = `<p style="color: red;">Failed to load profile.</p>`;
                transactionsBody.innerHTML = `<tr><td colspan="3" style="color: red;">Failed to load transactions. Error: ${error}</td></tr>`;
                console.error('There was a problem with the fetch operation:', error);
            });
    }

    // Handle the submission of the new transaction form
    transactionForm.addEventListener('submit', (event) => {
        event.preventDefault();

        const description = document.getElementById('description').value;
        const amount = parseFloat(document.getElementById('amount').value);

        if (!description || isNaN(amount)) {
            alert('Please fill in both fields correctly.');
            return;
        }

        const newTransaction = {
            userId: userId,
            description: description,
            amount: amount,
        };

        fetch('http://localhost:8000/api/transactions', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(newTransaction),
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(data => {
            console.log('Transaction added:', data);
            transactionForm.reset(); // Clear the form
            fetchAndRenderData(); // Refresh the data on the page
        })
        .catch(error => {
            console.error('Error adding transaction:', error);
            alert('Failed to add transaction. See console for details.');
        });
    });

    // Initial data load when the page is opened
    fetchAndRenderData();
});
