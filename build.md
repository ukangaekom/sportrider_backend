# SportRider



# Aim:
You are to build a high performance delivery app backend in python using fastapi with security at your core priority.




## Product Description
Sportrider is an item delivery app where users find riders(vehicles owners) to help them in delivery strictly based on location proximity and closeness to each others location. Riders are paid via the app into a centralized business account owned by stridespot management which we disburse at the end of the day and claim our fees form the payment. 
Stridespot is able to scale to 50k req/sec as it uses python fastapi with high performance at it core. 



## Business Flow
1. A user registers into the platform or logs in.
2. The user creates and order, set by his origin location as default and the destination of the delivery.
3. The user fills in the phone number and name of the person in the delivered order.
4. The user creates the order and a driver is quickly matched to the user's location.
5. The driver accepts the order and the user can track the driver and the driver can track the user.
6. The user pays the driver via our platform which goes to the platform central saving account but the amount get's added to the drivers financial database identified by his id in the platform.
7. The driver carries the order.
8. The order is now pending order and marked as successful when the driver delivers the order.
9. The sender user is notified once the driver delivers the order as the driver has to confirm that the order is delivered.
10. Every state update for the user and the drivers are made.
11. At the end of the day, the platform pays out all the driver's earning for the day. 
12. The process is complete.






## Tech Stacks
1. Database => Postgres
2. Backend Framework => Python(FastApi)
3. Streaming Service => Redpanda or Kafka or Fluvio
4. Email Service => reqwest or httpio network request via external api
5. Cache => Redis or DragonFly
6. Financial Database => Tiger Beetle
7. Finance Payment API => Opay Business
8. Google OTP Serivce SDK => Google OTP service provider to verify phone numbers





## Core Data Flow Requirements
1. SSE(Server Sent Event): The application must have a server sent event for broadcasting or notifying users when there is a location match to kindly book a rider(driver). Note, this is for active users are have placed their delivery request. This is to notify a user and driver for matching. This is also to notify the driver that a payment is successfully made in his platform account. This is also to notify user that order has been successfully delivered.

2. Websocket or Injestion Protocol: The application must have a high performance streaming implementation be it websocket or an alternative that currently gets the location of active riders every 2 minutes and matches with the pending location of origin for a particular created pending order. This is to notify the users and also the riders as well in the nearest zone.

3. Rest API: This is for normal application request which can be get request, post request, update request, create request and more.



## Core User Specification Requirements

### Registration
1. A user must register with the following details, `Full Name`, `email`, `phone number` and `password` The phone number is verified via OTP service. 



### Login
1. A user must be able to login with his `email` and `password`


### Payment
1. Once an order is accepted by a driver, the user must pay for the order via our platform api straight to our opay account.


### Dashboard
1. A user must see all his or her order, must pending and delivered.
2. A user must see past notification.
3. A user must be able to see how much he or she has paid in total for orders in the platform.




## Core Driver Specification Requirements


### Registration
1. A driver must register with the following details, `Full Name`, `email`, `phone number`. The phone number is verified via OTP service. 

2. After registeration, a driver must verify with the following, `NIN` or `Driver's License` or `Voter's Card`, `Vehicle Plat No`, `Vehicle Type(Tricylce, Car, MotorCycle)`, `Vehicle Color`, `State Location`.

3. After verification of details, the driver must be able to set his account details with `Name`(Name must match the registration name), `Bank`, `Account Number`.


### Login
1. A driver must be able to login with his `email` and  `password`


### Payment
1. A driver must having his payment tracking field. `Total Earned` which is paid out money, `Pending` which is unpaid out money and `Fees` percent.


2. `Fees` percent are used to deduct the amount of an paid order before paying out to the driver.

3. Payment must be made to the a centralized opay account which will be set the enviroment file showing the driver's ID which it is paid to.

4. Once payment is made, the amount of money paid successfully, the amount will be registered in tigerbeetle database for that driver's id. Note, the tigerbeetle database will have two clusters, one for paid_out and one for paid_in. Once payment is made, the tigerbeetle beetle paid_in cluster updates with that particular driver id. Once we pay the driver out, the tigerbeetle paid_out cluster is update and the other amount is deducted. 





### Dashboard

1. The dashboard must show the `total drivers delivered` orders.
2. The dashboard must show the `pending orders` and `accepted orders`.
3. The dashboard must show `rejected orders`.
4. The dashboard must show the drivers operating location which is their state of operation `state`.




## Healthy Practices
1. The codebase should be well structured seperating the driver and the user folder and implementing their logic securely.
2. The API implementation should be clean, using high performance features and well optimized. 
3. The whole code base must carry out the business flow.



## Security


### Dependency Injection
1. The code base should be resistance against dependency injection

### SQL Injection
2. The SQL database should not be able to be injected, close all vulnerable loops

### Access Control
3. Resources should not be exposed that it can be access by external entities.



### Input Invalidation
4. All inputs must be validated


## Testing
1. The code base should be tested rigorously for every feature
2. Unit test, Integration Test, Fuzzing test, Mutation Test, and Formal Verification test should be carried otu. 


